// The few calls of CTranslate2's C++ API that the translator needs, behind a C face. Built by build.sh
// into a library and opened at run time by bridge.c. No exception leaves it.
#include <cstdint>
#include <cstring>
#include <iterator>
#include <sstream>
#include <string>
#include <vector>

#include <ctranslate2/translator.h>

#ifdef _WIN32
#define FACE extern "C" __declspec(dllexport)
#else
#define FACE extern "C" __attribute__((visibility("default")))
#endif

using Batch = std::vector<std::vector<std::string>>;

static void say(char *why, size_t size, const char *text) {
  if (!size) return;
  std::strncpy(why, text, size - 1);
  why[size - 1] = 0;
}

FACE void *yomibento_shim_open(const char *dir, int threads, char *why, size_t why_size) {
  try {
    ctranslate2::ReplicaPoolConfig config;
    config.num_threads_per_replica = threads;
    return new ctranslate2::Translator(dir, ctranslate2::Device::CPU, ctranslate2::ComputeType::INT8, {0}, false, config);
  } catch (const std::exception &e) {
    say(why, why_size, e.what());
  } catch (...) {
    say(why, why_size, "the translation model did not load");
  }
  return nullptr;
}

// `in` holds one line of tokens a line, separated by spaces. Writes the translations the same way and
// answers their size, or -1 after a failure.
FACE int64_t yomibento_shim_translate(void *translator, const char *in, size_t in_size, char *out, size_t out_size,
                                       char *why, size_t why_size) {
  try {
    Batch batch;
    std::istringstream lines(std::string(in, in_size));
    for (std::string line; std::getline(lines, line);) {
      std::istringstream words(line);
      batch.emplace_back(std::istream_iterator<std::string>(words), std::istream_iterator<std::string>());
    }
    ctranslate2::TranslationOptions options;
    options.beam_size = 5;
    std::string text;
    for (const auto &result : static_cast<ctranslate2::Translator *>(translator)->translate_batch(batch, options)) {
      for (const auto &token : result.output()) text.append(token).push_back(' ');
      text.push_back('\n');
    }
    if (text.size() > out_size) {
      say(why, why_size, "the translation is longer than its buffer");
      return -1;
    }
    std::memcpy(out, text.data(), text.size());
    return static_cast<int64_t>(text.size());
  } catch (const std::exception &e) {
    say(why, why_size, e.what());
  } catch (...) {
    say(why, why_size, "translation failed");
  }
  return -1;
}

FACE void yomibento_shim_close(void *translator) {
  delete static_cast<ctranslate2::Translator *>(translator);
}
