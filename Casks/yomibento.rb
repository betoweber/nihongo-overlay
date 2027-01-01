# brew tap betoweber/yomibento https://github.com/betoweber/yomibento
# brew install --cask yomibento
# packaging/release.sh writes the version and the checksum.
cask "yomibento" do
  version "0.2.2"
  sha256 "d3155d8e051faa6cdc0872e34ae9cff5f8170ea4bc76bcee88825b33824c89af"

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
    The automatic translation is for research only, not commercial use.
  EOS
end
