# brew tap betoweber/yomibento https://github.com/betoweber/yomibento
# brew install --cask yomibento
# packaging/release.sh writes the version and the checksum.
cask "yomibento" do
  version "0.2.1"
  sha256 "38b5910f7a255855f58c5738c5293b1142c38cdd61be3a85693590c1a7b076e6"

  url "https://github.com/betoweber/yomibento/releases/download/v#{version}/Yomibento-macos-arm64-app.tar.gz"
  name "Yomibento"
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
    Yomibento and Yomibento Study are in the Applications folder of your home.
    The first time, macOS asks to let Yomibento record the screen: allow it and open it again.
  EOS
end
