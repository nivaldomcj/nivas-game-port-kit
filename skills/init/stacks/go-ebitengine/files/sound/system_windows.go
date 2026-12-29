package sound

import "syscall"

// Without a device Oto plays into nothing on Windows and doesn't say so.
func systemHasDevice() bool {
	count, _, _ := syscall.NewLazyDLL("winmm.dll").NewProc("waveOutGetNumDevs").Call()
	return count > 0
}
