/* Runs PP-OCRv6's detector and recognizer through ONNX Runtime's C API, with the page resized and
 * normalized here. The library is loaded at run time. The API is a table of functions whose order
 * never changes, so the few that are called need their positions and not the headers. */
#include <stdint.h>
#include <stdlib.h>
#include <string.h>

#ifdef _WIN32
#include <windows.h>
static void *load(const char *path) {
    wchar_t wide[1024];
    if (!MultiByteToWideChar(CP_UTF8, 0, path, -1, wide, 1024)) return 0;
    for (wchar_t *p = wide; *p; p++) if (*p == '/') *p = '\\';
    /* What it needs may lie beside it or beside the program. */
    return (void *)LoadLibraryExW(wide, 0, LOAD_LIBRARY_SEARCH_DLL_LOAD_DIR | LOAD_LIBRARY_SEARCH_DEFAULT_DIRS);
}
#define SYMBOL(handle, name) (void *)GetProcAddress((HMODULE)(handle), name)
#else
#include <dlfcn.h>
#define load(path) dlopen(path, RTLD_NOW | RTLD_LOCAL)
#define SYMBOL(handle, name) dlsym(handle, name)
#endif

enum {
    GetErrorMessage = 2, CreateEnv = 3, DisableTelemetryEvents = 6, CreateSessionFromArray = 8, Run = 9,
    CreateSessionOptions = 10, DisableMemPattern = 17, DisableCpuMemArena = 19, SetSessionLogSeverityLevel = 22,
    SetSessionGraphOptimizationLevel = 23, SetIntraOpNumThreads = 24, CreateTensorWithDataAsOrtValue = 49,
    GetTensorMutableData = 51, GetDimensionsCount = 61, GetDimensions = 62, GetTensorTypeAndShape = 65,
    CreateCpuMemoryInfo = 69, ReleaseEnv = 92, ReleaseStatus = 93, ReleaseMemoryInfo = 94, ReleaseSession = 95,
    ReleaseValue = 96, ReleaseTensorTypeAndShapeInfo = 99, ReleaseSessionOptions = 100, AddSessionConfigEntry = 130,
};
enum { API_VERSION = 17, FLOATS = 1, LOG_ERROR = 3, OPTIMIZE_ALL = 99, HIGH = 48 };
enum { TILE_WIDE = 768, TILE_HIGH = 448, OVERLAP = 64 };

typedef struct { const void *(*api)(uint32_t); const char *(*version)(void); } ApiBase;
typedef struct { void *const *api; void *env, *memory, *det, *rec, *comic, *large; } Engine;
typedef struct { char *text; size_t size; } Message;

#define CALL(api, name, params, ...) ((void *(*) params)(api)[name])(__VA_ARGS__)
#define FREE(api, name, value) do { if (value) ((void (*)(void *))(api)[name])(value); } while (0)

static void say(Message m, const char *text) {
    if (!m.size) return;
    strncpy(m.text, text, m.size - 1);
    m.text[m.size - 1] = 0;
}

/* True after a failure, whose reason it puts in `m`. */
static int failed(void *const *api, void *status, Message m) {
    if (!status) return 0;
    say(m, ((const char *(*)(void *))api[GetErrorMessage])(status));
    FREE(api, ReleaseStatus, status);
    return 1;
}

/* The arena, the memory patterns and prepacking keep hundreds of megabytes, and spinning threads
 * burn the processor that a game needs. */
static void *session(Engine *e, const uint8_t *model, size_t size, int threads, Message m) {
    void *options = 0, *made = 0;
    void *const *api = e->api;
    if (failed(api, CALL(api, CreateSessionOptions, (void **), &options), m)) return 0;
    if (failed(api, CALL(api, DisableCpuMemArena, (void *), options), m) ||
        failed(api, CALL(api, DisableMemPattern, (void *), options), m) ||
        failed(api, CALL(api, AddSessionConfigEntry, (void *, const char *, const char *), options, "session.intra_op.allow_spinning", "0"), m) ||
        failed(api, CALL(api, AddSessionConfigEntry, (void *, const char *, const char *), options, "session.disable_prepacking", "1"), m) ||
        failed(api, CALL(api, SetIntraOpNumThreads, (void *, int), options, threads), m) ||
        failed(api, CALL(api, SetSessionGraphOptimizationLevel, (void *, int), options, OPTIMIZE_ALL), m) ||
        failed(api, CALL(api, SetSessionLogSeverityLevel, (void *, int), options, LOG_ERROR), m) ||
        failed(api, CALL(api, CreateSessionFromArray, (void *, const void *, size_t, void *, void **), e->env, model, size, options, &made), m))
        made = 0;
    FREE(api, ReleaseSessionOptions, options);
    return made;
}

void yomibento_reader_ocr_close(uint64_t engine) {
    Engine *e = (Engine *)(uintptr_t)engine;
    if (!e) return;
    FREE(e->api, ReleaseSession, e->det);
    FREE(e->api, ReleaseSession, e->large);
    FREE(e->api, ReleaseSession, e->comic);
    FREE(e->api, ReleaseSession, e->rec);
    FREE(e->api, ReleaseMemoryInfo, e->memory);
    FREE(e->api, ReleaseEnv, e->env);
    free(e);
}

/* `library` ends in a NUL byte. Answers 0 after a failure. */
uint64_t yomibento_reader_ocr_open(const uint8_t *library, size_t library_size, const uint8_t *det, size_t det_size,
                                 const uint8_t *rec, size_t rec_size, const uint8_t *large, size_t large_size, const uint8_t *comic, size_t comic_size, int32_t threads, uint8_t *text, size_t text_size) {
    Message m = {(char *)text, text_size};
    (void)library_size;
    void *handle = load((const char *)library);
    if (!handle) { say(m, "ONNX Runtime did not load"); return 0; }
    const ApiBase *(*base)(void) = (const ApiBase *(*)(void))SYMBOL(handle, "OrtGetApiBase");
    void *const *api = base ? base()->api(API_VERSION) : 0;
    if (!api) { say(m, "this ONNX Runtime has no C API"); return 0; }
    Engine *e = calloc(1, sizeof *e);
    if (!e) { say(m, "out of memory"); return 0; }
    e->api = api;
    if (failed(api, CALL(api, CreateEnv, (int, const char *, void **), LOG_ERROR, "yomibento", &e->env), m) ||
        failed(api, CALL(api, DisableTelemetryEvents, (void *), e->env), m) ||
        failed(api, CALL(api, CreateCpuMemoryInfo, (int, int, void **), 0, 0, &e->memory), m) ||
        !(e->det = session(e, det, det_size, threads, m)) ||
        !(e->rec = session(e, rec, rec_size, 4, m)) ||
        (large_size && !(e->large = session(e, large, large_size, threads, m))) ||
        (comic_size && !(e->comic = session(e, comic, comic_size, 4, m)))) {
        yomibento_reader_ocr_close((uint64_t)(uintptr_t)e);
        return 0;
    }
    return (uint64_t)(uintptr_t)e;
}

/* The points from which one of `to` points along a side of `from` is made, and the weight of the
 * first `n` of them: those nearer than one point of the coarser side, the nearest the most. */
typedef struct { int64_t first, n; } Span;

static Span span(int64_t i, int64_t from, int64_t to, float *weights) {
    float step = (float)from / to, reach = step > 1 ? step : 1, middle = (i + 0.5f) * step - 0.5f, sum = 0;
    int64_t first = (int64_t)(middle - reach + 1), last = (int64_t)(middle + reach);
    if (middle - reach < 0) first = 0;
    if (last > from - 1) last = from - 1;
    for (int64_t k = first; k <= last; k++) {
        float distance = k > middle ? k - middle : middle - k;
        sum += weights[k - first] = distance < reach ? reach - distance : 0;
    }
    for (int64_t k = first; k <= last; k++) weights[k - first] /= sum;
    return (Span){first, last - first + 1};
}

/* The box of the page resized to `tw` x `th` as blue, green and red planes from -1 to 1, into
 * planes `stride` wide. Bilinear with pixel centres; made smaller, every pixel counts, or thin
 * strokes would fall between the points. A turned line is rotated a quarter counterclockwise, so
 * `tw` runs down the box. Answers 0 when out of memory. */
static int planes(const uint8_t *rgba, int64_t page, int64_t left, int64_t top, int64_t w, int64_t h,
                  int turned, int64_t tw, int64_t th, float *out, int64_t stride) {
    int64_t rw = turned ? h : w, rh = turned ? w : h, most = 2 * (rw / tw + 1) + 2, tall = 2 * (rh / th + 1) + 2;
    Span *spans = malloc(tw * sizeof *spans);
    float *across = malloc(tw * most * sizeof *across), *down = malloc(tall * sizeof *down), *row = malloc(3 * rw * sizeof *row);
    int ok = spans && across && down && row;
    if (ok) for (int64_t x = 0; x < tw; x++) spans[x] = span(x, rw, tw, across + x * most);
    for (int64_t y = 0; ok && y < th; y++) {
        Span rows = span(y, rh, th, down);
        memset(row, 0, 3 * rw * sizeof *row);
        for (int64_t k = 0; k < rows.n; k++) {
            /* Turned, a column of the result is a row of the box and rows count from its right. */
            int64_t at = rows.first + k, step = turned ? page * 4 : 4;
            const uint8_t *from = rgba + 4 * (turned ? top * page + left + w - 1 - at : (top + at) * page + left);
            for (int64_t x = 0; x < rw; x++, from += step)
                for (int c = 0; c < 3; c++) row[3 * x + c] += from[2 - c] * down[k];
        }
        for (int64_t x = 0; x < tw; x++) {
            const float *weights = across + x * most, *from = row + 3 * spans[x].first;
            float sum[3] = {0};
            for (int64_t k = 0; k < spans[x].n; k++) for (int c = 0; c < 3; c++) sum[c] += from[3 * k + c] * weights[k];
            for (int c = 0; c < 3; c++) out[(c * th + y) * stride + x] = sum[c] / 127.5f - 1.0f;
        }
    }
    free(spans);
    free(across);
    free(down);
    free(row);
    return ok;
}

static void *tensor(Engine *e, void *data, size_t size, const int64_t *shape, Message m) {
    void *value = 0;
    void *status = CALL(e->api, CreateTensorWithDataAsOrtValue, (void *, void *, size_t, const int64_t *, size_t, int, void **),
                        e->memory, data, size, shape, 4, FLOATS, &value);
    return failed(e->api, status, m) ? 0 : value;
}

static void *run(Engine *e, void *model, void *input, Message m) {
    const char *name = "x", *output = "fetch_name_0";
    void *result = 0;
    if (!input || failed(e->api, CALL(e->api, Run, (void *, void *, const char *const *, void *const *, size_t, const char *const *, size_t, void **),
                                      model, 0, &name, &input, 1, &output, 1, &result), m)) return 0;
    return result;
}

/* Where tile `i` of `n` starts along a side of `full` points, on the detector's 32-point grid. */
static int64_t start_of(int64_t i, int64_t n, int64_t full, int64_t tile) {
    return n < 2 ? 0 : (i * (full - tile) / (n - 1) + 16) / 32 * 32;
}

/* Fills `map`, `th` rows of `tw`, with how likely each point belongs to a line. The detector's
 * memory grows with what it sees at once, so it sees the page in overlapping tiles, and each point
 * comes from the tile whose middle is nearest. Answers 1, or 0 after a failure. */
int32_t yomibento_reader_ocr_detect(uint64_t engine, const uint8_t *rgba, size_t rgba_size, int64_t width, int64_t height,
                                  int32_t large, int64_t tw, int64_t th, float *map, size_t map_size, uint8_t *text, size_t text_size) {
    Engine *e = (Engine *)(uintptr_t)engine;
    Message m = {(char *)text, text_size};
    (void)rgba_size;
    (void)map_size;
    int64_t cw = tw < TILE_WIDE ? tw : TILE_WIDE, ch = th < TILE_HIGH ? th : TILE_HIGH;
    int64_t across = tw > cw ? (tw - OVERLAP + cw - OVERLAP - 1) / (cw - OVERLAP) : 1;
    int64_t down = th > ch ? (th - OVERLAP + ch - OVERLAP - 1) / (ch - OVERLAP) : 1;
    float *page = malloc(3 * tw * th * sizeof *page), *x = malloc(3 * cw * ch * sizeof *x);
    int ok = page && x && planes(rgba, width, 0, 0, width, height, 0, tw, th, page, tw);
    if (!ok) say(m, "out of memory");
    /* What the detectors were trained with: the mean and the spread of each plane, blue first. */
    static const float mean[3] = {0.485f, 0.456f, 0.406f}, spread[3] = {0.229f, 0.224f, 0.225f};
    for (int c = 0; ok && c < 3; c++) for (int64_t i = c * tw * th; i < (c + 1) * tw * th; i++)
        page[i] = ((page[i] + 1) / 2 - mean[c]) / spread[c];
    for (int64_t j = 0; ok && j < down; j++) for (int64_t i = 0; ok && i < across; i++) {
        int64_t left = start_of(i, across, tw, cw), top = start_of(j, down, th, ch);
        for (int c = 0; c < 3; c++) for (int64_t y = 0; y < ch; y++)
            memcpy(x + (c * ch + y) * cw, page + (c * th + top + y) * tw + left, cw * sizeof *x);
        int64_t shape[] = {1, 3, ch, cw};
        void *input = tensor(e, x, 3 * cw * ch * sizeof *x, shape, m), *result = run(e, large ? e->large : e->det, input, m);
        float *data = 0;
        ok = result && !failed(e->api, CALL(e->api, GetTensorMutableData, (void *, void **), result, (void **)&data), m);
        if (ok) {
            /* Up to the middle of what two neighbours both see. */
            int64_t from_x = i ? (left + start_of(i - 1, across, tw, cw) + cw) / 2 : 0;
            int64_t to_x = i + 1 < across ? (start_of(i + 1, across, tw, cw) + left + cw) / 2 : tw;
            int64_t from_y = j ? (top + start_of(j - 1, down, th, ch) + ch) / 2 : 0;
            int64_t to_y = j + 1 < down ? (start_of(j + 1, down, th, ch) + top + ch) / 2 : th;
            for (int64_t y = from_y; y < to_y; y++)
                memcpy(map + y * tw + from_x, data + (y - top) * cw + from_x - left, (to_x - from_x) * sizeof *map);
        }
        FREE(e->api, ReleaseValue, input);
        FREE(e->api, ReleaseValue, result);
    }
    free(page);
    free(x);
    return ok;
}

/* Reads the line in the box: `drawn` columns of it, padded to `padded`. For each step of the
 * recognizer, the likeliest class and its probability. Answers the steps, or -1 after a failure. */
int64_t yomibento_reader_ocr_read(uint64_t engine, const uint8_t *rgba, size_t rgba_size, int64_t width,
                                int64_t left, int64_t top, int64_t right, int64_t bottom, int32_t turned, int32_t comic, int64_t drawn, int64_t padded,
                                int64_t *labels, size_t labels_size, float *sure, size_t sure_size, uint8_t *text, size_t text_size) {
    Engine *e = (Engine *)(uintptr_t)engine;
    void *const *api = e->api;
    Message m = {(char *)text, text_size};
    (void)rgba_size;
    float *x = calloc(3 * HIGH * padded, sizeof *x), *data = 0;
    if (!x || !planes(rgba, width, left, top, right - left, bottom - top, turned, drawn, HIGH, x, padded)) {
        say(m, "out of memory");
        free(x);
        return -1;
    }
    int64_t shape[] = {1, 3, HIGH, padded}, dims[3] = {0}, steps = -1;
    size_t rank = 0;
    void *input = tensor(e, x, 3 * HIGH * padded * sizeof *x, shape, m), *result = run(e, comic ? e->comic : e->rec, input, m), *info = 0;
    if (result && !failed(api, CALL(api, GetTensorTypeAndShape, (void *, void **), result, &info), m) &&
        !failed(api, CALL(api, GetDimensionsCount, (void *, size_t *), info, &rank), m) && rank == 3 &&
        !failed(api, CALL(api, GetDimensions, (void *, int64_t *, size_t), info, dims, 3), m) &&
        !failed(api, CALL(api, GetTensorMutableData, (void *, void **), result, (void **)&data), m)) {
        if ((size_t)dims[1] <= labels_size && (size_t)dims[1] <= sure_size) {
            steps = dims[1];
            for (int64_t t = 0; t < steps; t++) {
                const float *p = data + t * dims[2];
                int64_t best = 0;
                for (int64_t c = 1; c < dims[2]; c++) if (p[c] > p[best]) best = c;
                labels[t] = best;
                sure[t] = p[best];
            }
        } else say(m, "the recognizer answered more steps than a line has columns");
    }
    FREE(api, ReleaseTensorTypeAndShapeInfo, info);
    FREE(api, ReleaseValue, input);
    FREE(api, ReleaseValue, result);
    free(x);
    return steps;
}
