# Builds for Windows with llvm-mingw: Clang with all it needs, in one folder
# and without Visual Studio. It is downloaded once, pinned to a release and
# its SHA-256, into .cache. Works on Windows itself and on a Mac.
set(release 20261215)
set(files https://github.com/mstorsjo/llvm-mingw/releases/download/${release})
if(CMAKE_HOST_SYSTEM_NAME STREQUAL "Windows")
  set(name llvm-mingw-${release}-ucrt-x86_64)
  set(archive ${name}.zip)
  set(sha256 3a8a99a53ba23f48e8f9c41214e3170a97aeb1b0b7d9dd2eb4e2c514669a2797)
  set(program .exe)
else()
  set(name llvm-mingw-${release}-ucrt-macos-universal)
  set(archive ${name}.tar.xz)
  set(sha256 b4351e7d29b9b0a706802a29e9006b0c617e06608d8d781d521d463c783bf46c)
  set(CMAKE_SYSTEM_NAME Windows)
  set(CMAKE_SYSTEM_PROCESSOR x86_64)
endif()

get_filename_component(cache ${CMAKE_CURRENT_LIST_DIR}/../.cache ABSOLUTE)
set(tools ${cache}/tools/${name})
if(NOT EXISTS ${tools}/LICENSE.TXT)
  message(STATUS "Getting the compiler for Windows: ${archive}")
  file(DOWNLOAD ${files}/${archive} ${cache}/downloads/${archive}
    EXPECTED_HASH SHA256=${sha256}
  )
  # Unpacked beside its place, which it takes when it is whole.
  set(unpacked ${cache}/tools/new)
  file(REMOVE_RECURSE ${unpacked} ${tools})
  file(ARCHIVE_EXTRACT
    INPUT ${cache}/downloads/${archive} DESTINATION ${unpacked}
  )
  file(RENAME ${unpacked}/${name} ${tools})
  file(REMOVE_RECURSE ${unpacked})
  # The download is not needed again.
  file(REMOVE ${cache}/downloads/${archive})
endif()

set(target x86_64-w64-mingw32)
set(CMAKE_C_COMPILER ${tools}/bin/${target}-clang${program})
set(CMAKE_CXX_COMPILER ${tools}/bin/${target}-clang++${program})
set(CMAKE_RC_COMPILER ${tools}/bin/${target}-windres${program})
# No DLLs but those Windows has.
set(CMAKE_EXE_LINKER_FLAGS_INIT -static)
# Nothing from the computer that builds.
set(CMAKE_FIND_ROOT_PATH ${tools}/${target})
set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)
