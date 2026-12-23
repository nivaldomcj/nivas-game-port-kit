#!/usr/bin/env bash
# The packages that the game's build needs on Linux, one a line: a compiler
# and what SDL talks to the desktop, the sound and the gamepads with.
#
#   scripts/linux-packages.sh apt | dnf | pacman
set -euo pipefail

case ${1:-} in
  # Debian, Ubuntu and their relatives.
  apt)
    cat <<'END'
clang
cmake
curl
libasound2-dev
libdbus-1-dev
libdecor-0-dev
libegl-dev
libpipewire-0.3-dev
libpulse-dev
libudev-dev
libvulkan1
libwayland-dev
libx11-dev
libxcursor-dev
libxext-dev
libxfixes-dev
libxi-dev
libxkbcommon-dev
libxrandr-dev
libxss-dev
libxtst-dev
ninja-build
pkg-config
wayland-protocols
END
    ;;
  # Fedora and its relatives.
  dnf)
    cat <<'END'
alsa-lib-devel
clang
cmake
curl
dbus-devel
libX11-devel
libXScrnSaver-devel
libXcursor-devel
libXext-devel
libXfixes-devel
libXi-devel
libXrandr-devel
libXtst-devel
libdecor-devel
libxkbcommon-devel
mesa-libEGL-devel
ninja-build
pipewire-devel
pkgconf-pkg-config
pulseaudio-libs-devel
systemd-devel
vulkan-loader
wayland-devel
wayland-protocols-devel
END
    ;;
  # Arch and its relatives.
  pacman)
    cat <<'END'
alsa-lib
clang
cmake
curl
dbus
libdecor
libglvnd
libpipewire
libpulse
libx11
libxcursor
libxext
libxfixes
libxi
libxkbcommon
libxrandr
libxss
libxtst
ninja
pkgconf
systemd-libs
vulkan-icd-loader
wayland
wayland-protocols
END
    ;;
  *)
    echo "usage: $0 apt | dnf | pacman" >&2
    exit 2
    ;;
esac
