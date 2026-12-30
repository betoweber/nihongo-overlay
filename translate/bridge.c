/* Opens CTranslate2 and the shim over it (shim/ct2.cpp) at run time, so that the program starts and
 * links without them. */
#include <stdint.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static void say(uint8_t *why, size_t size, const char *text) {
    if (size) snprintf((char *)why, size, "%s", text ? text : "unknown error");
}

#ifdef _WIN32
#include <windows.h>
#define SHIM "yomibento_ct2.dll"
#define SLASH '\\'
#define SYMBOL(handle, name) (void *)GetProcAddress((HMODULE)(handle), name)
#define trim() ((void)0)
static const char *problem(void) {
    static char text[64];
    snprintf(text, sizeof text, "a library did not load (Windows error %lu)", GetLastError());
    return text;
}
/* What it needs may lie beside it or beside the program. */
static void *load(const char *path) {
    wchar_t wide[1024];
    if (!MultiByteToWideChar(CP_UTF8, 0, path, -1, wide, 1024)) return 0;
    for (wchar_t *p = wide; *p; p++) if (*p == '/') *p = '\\';
    return (void *)LoadLibraryExW(wide, 0, LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR | LOAD_LIBRARY_SEARCH_DEFAULT_DIRS);
}
static size_t myself(char *path, size_t size) {
    wchar_t wide[1024];
    DWORD n = GetModuleFileNameW(0, wide, 1024);
    return n && n < 1024 && WideCharToMultiByte(CP_UTF8, 0, wide, -1, path, (int)size, 0, 0) ? strlen(path) : 0;
}
#else
#include <dlfcn.h>
#include <unistd.h>
#define SLASH '/'
#define SYMBOL(handle, name) dlsym(handle, name)
#define problem() dlerror()
#ifdef __APPLE__
/* The shim finds the library's functions among those of everything open. */
#define load(path) dlopen(path, RTLD_NOW | RTLD_GLOBAL)
#include <mach-o/dyld.h>
#define SHIM "libyomibento_ct2.dylib"
#define trim() ((void)0)
static size_t myself(char *path, size_t size) {
    uint32_t n = (uint32_t)size;
    return _NSGetExecutablePath(path, &n) ? 0 : strlen(path);
}
#else
#include <malloc.h>
#define load(path) dlopen(path, RTLD_NOW | RTLD_LOCAL)
#define SHIM "libyomibento_ct2.so"
#define trim() malloc_trim(0)
static size_t myself(char *path, size_t size) {
    ssize_t n = readlink("/proc/self/exe", path, size - 1);
    if (n <= 0) return 0;
    path[n] = 0;
    return (size_t)n;
}
#endif
#endif

/* long and size_t, but alike everywhere: Windows' long is short. */
typedef int64_t (*Translate)(void *, const char *, size_t, char *, size_t, char *, size_t);
typedef struct { void *model; Translate translate; void (*close)(void *); } Handle;

/* The shim lies beside the program, or else beside the library. */
static void *shim(const char *library) {
    char path[4096];
    if (myself(path, sizeof path - sizeof SHIM)) {
        char *end = strrchr(path, SLASH);
        if (end) {
            strcpy(end + 1, SHIM);
            void *h = load(path);
            if (h) return h;
        }
    }
    const char *slash = strrchr(library, '/');
    snprintf(path, sizeof path, "%.*s%s", slash ? (int)(slash - library + 1) : 0, library, SHIM);
    return load(path);
}

/* `dir` and `library` end in a NUL byte. Answers 0 after a failure. */
uint64_t yomibento_ct2_open(const uint8_t *dir, size_t dir_size, const uint8_t *library, size_t library_size,
                          int32_t threads, uint8_t *why, size_t why_size) {
    (void)dir_size, (void)library_size;
    /* Threads that wait for work sleep and do not spin. Read by OpenMP when it loads. */
#ifdef _WIN32
    if (!GetEnvironmentVariableW(L"OMP_WAIT_POLICY", 0, 0)) SetEnvironmentVariableW(L"OMP_WAIT_POLICY", L"PASSIVE");
#else
    setenv("OMP_WAIT_POLICY", "PASSIVE", 0);
#endif
    /* Both stay loaded: OpenMP does not survive being unloaded. */
    if (!load((const char *)library)) { say(why, why_size, problem()); return 0; }
    void *h = shim((const char *)library);
    if (!h) { say(why, why_size, problem()); return 0; }
    void *(*open)(const char *, int, char *, size_t) = (void *(*)(const char *, int, char *, size_t))SYMBOL(h, "yomibento_shim_open");
    Handle *t = calloc(1, sizeof *t);
    if (!t || !open) { say(why, why_size, "the translation shim is not usable"); free(t); return 0; }
    t->translate = (Translate)SYMBOL(h, "yomibento_shim_translate");
    t->close = (void (*)(void *))SYMBOL(h, "yomibento_shim_close");
    if (!t->translate || !t->close) { say(why, why_size, "the translation shim is not usable"); free(t); return 0; }
    t->model = open((const char *)dir, threads, (char *)why, why_size);
    if (!t->model) { free(t); return 0; }
    return (uint64_t)(uintptr_t)t;
}

int64_t yomibento_ct2_translate(uint64_t handle, const uint8_t *in, size_t in_size, uint8_t *out, size_t out_size,
                              uint8_t *why, size_t why_size) {
    Handle *t = (Handle *)(uintptr_t)handle;
    return t->translate(t->model, (const char *)in, in_size, (char *)out, out_size, (char *)why, why_size);
}

void yomibento_ct2_close(uint64_t handle) {
    Handle *t = (Handle *)(uintptr_t)handle;
    t->close(t->model);
    free(t);
    trim();
}
