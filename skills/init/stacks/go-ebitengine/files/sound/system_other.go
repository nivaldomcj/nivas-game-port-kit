//go:build !windows

package sound

// Oto says it itself when there is no device.
func systemHasDevice() bool { return true }
