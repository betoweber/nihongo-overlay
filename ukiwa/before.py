"""What still has the first name of this app, Yomibento (until 0.2.3), and why. Everything else is called Ukiwa.

All of it is for who has the app since then; a new name there would lose something of theirs or stop an update halfway.

Kept as it was:
- The data folder `yomibento` (config.py, reader/places.blood): words, settings and models are in it.
- macOS: the identifier `io.github.betoweber.yomibento`, by which it remembers what the app may do, and the launch agents.
- Windows: the installer's folder and key (packaging/windows.nsi), the values of the Run key (startup.py), and the window class and
  the mutex by which a new overlay finds one that still runs (overlay/native/shell_win.c).
- Linux: the names of the menu entries, of GNOME's shortcut, of the windows and of the app at the desktop's portal. The desktop
  keeps the shortcut, the place in the task bar and the permission for pictures by them. And the overlay's socket and its lock,
  by which a new one finds one that still runs.
- The online copy: the service in deploy/compose.yml, which would leave the old container with the port; deploy/cloudflare/, whose
  worker would become a second one; the cookie and what it is made of (server.py), or everyone has to sign in again.
- Casks/yomibento.rb, and the packages under the names that 0.2.3 asks for (packaging/bundle.py --names-before).
- The address that takes problem reports (report.py).

Understood under both names:
- The package `yomibento` beside this one runs this one. Versions until 0.3.0 start what they have just installed by that name,
  on the computer and in the online copy, whose image is still the old one.
- The commands `yomibento` and `yomibento-study` are links where they already were (install.py, overlay/build.sh).
- The variables YOMIBENTO_* and the header, here below. The pictures of a report (report.py).
"""
import os

for _name in [n for n in os.environ if n.startswith("YOMIBENTO_")]:
    _value = os.environ.pop(_name)
    # Somebody set it, perhaps over what the image has. Only an empty PROGRAM says something: README.md.
    if _value or _name == "YOMIBENTO_PROGRAM":
        os.environ["UKIWA_" + _name.removeprefix("YOMIBENTO_")] = _value

# Sent in both, because what answers may be older: an online copy, a Study that is still open, the one that takes the reports.
HEADERS = {"X-Ukiwa": "1", "X-Yomibento": "1"}
# In each file we put in a menu or in the autostart folder, to know it by. The older ones have it, and who goes back to an older
# version needs it in the new ones.
MARK = "X-Yomibento=1"
