# brew tap betoweber/ukiwa https://github.com/betoweber/yomibento
# brew install --cask ukiwa
# packaging/release.sh writes the version and the checksum.
cask "ukiwa" do
  version "0.3.0"
  sha256 "b0e9ab2ba890e9e6afac58f08574781a69e89aa67ae5701c1d5fff9d77d7f241"

  url "https://github.com/betoweber/yomibento/releases/download/v#{version}/Ukiwa-macos-arm64-app.tar.gz"
  name "Ukiwa"
  desc "Read and learn the Japanese on your screen"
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
