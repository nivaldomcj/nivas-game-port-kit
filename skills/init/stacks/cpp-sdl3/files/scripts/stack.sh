# shellcheck shell=bash
# What scripts/check.sh does for C++, on top of what every port needs. It is
# read by that script, whose step, onFiles, mode, TOOLS and JOBS it uses.

# Configures and builds one preset.
buildPreset() {
  cmake --preset "$1" >/dev/null && cmake --build --preset "$1"
}

# clang-tidy on our sources, with the flags of the dev build. CMake does not
# put the SDK path in the compile commands on macOS, so it is passed here.
tidy() {
  local extra=()
  if [[ $(uname) == Darwin ]]; then
    extra=("--extra-arg=-isysroot$(xcrun --show-sdk-path)")
  fi
  # A few files at a time, several at once.
  onFiles 'src/*.cpp' 'tests/*.cpp' -- -P "$JOBS" -n 4 \
    "$TOOLS/clang-tidy" -p build/dev --quiet ${extra[@]+"${extra[@]}"}
}

stackLint() {
  step "clang-format" onFiles '*.cpp' '*.hpp' '*.h' '*.mm' -- \
    "$TOOLS/clang-format" --dry-run --Werror
}

stackFull() {
  step "build (dev)" buildPreset dev
  step "tests (dev)" ctest --preset dev -j "$JOBS"
  step "clang-tidy" tidy
  step "build (asan)" buildPreset asan
  step "tests (asan)" ctest --preset asan -j "$JOBS"
  if [[ $(uname) == Darwin ]]; then
    step "build (Windows)" buildPreset windows
  fi
}
