# Installing FFmpeg

FFmpeg is used by audio and media features. Install the executable for your
platform and make sure `ffmpeg` is available on the bot process's `PATH`.

| Platform | Installation method |
| --- | --- |
| Debian / Ubuntu / Linux Mint | `sudo apt update` followed by `sudo apt install ffmpeg`. |
| AlmaLinux / Rocky Linux | Enable EPEL and a compatible multimedia repository for your release, then install `ffmpeg` with DNF. |
| Fedora | Install `ffmpeg` with DNF after enabling a repository that provides the required build. Package availability varies by release. |
| Arch Linux | `sudo pacman -S ffmpeg` |
| macOS with Homebrew | `brew install ffmpeg` |
| Windows | Download a build from [Gyan](https://www.gyan.dev/ffmpeg/builds/), extract it, and add the directory containing `ffmpeg.exe` to `PATH`. |

Other builds and source downloads are listed on the
[official FFmpeg download page](https://ffmpeg.org/download.html).

## Verify installation

Open a new terminal after changing `PATH`, then run:

```shell
ffmpeg -version
```

If the command is not found, check `PATH` in the environment that starts the
bot. Restart the terminal, service, or IDE as needed to pick up changes.
Installing the Python `ffmpeg-python` package does not install the executable.
