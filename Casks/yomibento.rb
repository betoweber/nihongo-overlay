# The name until 0.2.3, for whoever installed it then: brew goes on updating it. Apart from the name it is ukiwa.rb.
# packaging/release.sh writes the version and the checksum of both.
cask "yomibento" do
  version "0.2.3"
  sha256 "1299d043c8d2ecdf383dce03aea7ff632627fdc8bf6e758f7ea5099ba2b984f8"

  url "https://github.com/betoweber/yomibento/releases/download/v#{version}/Ukiwa-macos-arm64-app.tar.gz"
  name "Ukiwa"
  desc "Read and learn the Japanese in your games"
  homepage "https://github.com/betoweber/yomibento"

  depends_on arch: :arm64
  depends_on macos: :sequoia

  installer script: {
    executable:   "yomibento/packaging/homebrew.sh",
    print_stdout: true,
  }

  # Also runs before an update, so the large downloads stay. Your words are never removed.
  uninstall script: {
    executable: "yomibento/packaging/homebrew.sh",
    args:       ["--remove", "--keep-downloads"],
  }

  zap trash: [
    "~/Library/Application Support/yomibento/dictionary.sqlite",
    "~/Library/Application Support/yomibento/lib",
    "~/Library/Application Support/yomibento/models",
  ]

  caveats <<~EOS
    Ukiwa and Ukiwa Study are in the Applications folder of your home.
    The first time, macOS asks to let Ukiwa record the screen: allow it and open it again.
    The automatic translation is for research only, not commercial use.
  EOS
end
