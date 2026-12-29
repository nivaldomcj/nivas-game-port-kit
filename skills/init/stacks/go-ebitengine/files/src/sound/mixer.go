package sound

import (
	"encoding/binary"
	"math"
	"slices"
	"sync"
	"time"
)

// mixer adds up all that plays at the moment. The device reads from it, in a
// goroutine of its own, and gets silence when nothing plays.
type mixer struct {
	mutex    sync.Mutex
	voices   []*Voice
	lastRead time.Time
}

// Voice is a sound that plays. It can be used at any time, also when the
// sound has ended or there is no device.
type Voice struct {
	output  *Output
	samples []float32
	at      int
	taken   int // samples in all, repetitions included
	repeats bool
	volume  float32
	isOver  bool // or stopped
}

// Stop ends the sound at once.
func (v *Voice) Stop() {
	v.output.mixer.mutex.Lock()
	defer v.output.mixer.mutex.Unlock()
	v.isOver = true
}

// SetVolume makes it louder or quieter: 1 is as recorded, 0 is silence.
func (v *Voice) SetVolume(volume float64) {
	v.output.mixer.mutex.Lock()
	defer v.output.mixer.mutex.Unlock()
	v.volume = float32(volume)
}

// IsPlaying is true until the sound has ended, was stopped, or lost its device.
func (v *Voice) IsPlaying() bool {
	if !v.output.HasDevice() {
		return false
	}
	v.output.mixer.mutex.Lock()
	defer v.output.mixer.mutex.Unlock()
	return !v.isOver
}

// Position is how much of it has been heard, repetitions included. What the
// device has taken but not played yet is left out, so it stops a little short of
// the end: IsPlaying says when a sound is over.
func (v *Voice) Position() time.Duration {
	v.output.mixer.mutex.Lock()
	defer v.output.mixer.mutex.Unlock()
	return max(time.Duration(v.taken/channels)*time.Second/SampleRate-2*readAhead, 0)
}

func (m *mixer) isHeard() bool {
	m.mutex.Lock()
	defer m.mutex.Unlock()
	return time.Since(m.lastRead) < patience
}

func (m *mixer) stopAll() {
	m.mutex.Lock()
	defer m.mutex.Unlock()
	for _, voice := range m.voices {
		voice.isOver = true
	}
	m.voices = nil
}

func (m *mixer) play(voice *Voice) {
	m.mutex.Lock()
	defer m.mutex.Unlock()
	m.voices = append(m.voices, voice)
}

func (m *mixer) Read(data []byte) (int, error) {
	m.mutex.Lock()
	defer m.mutex.Unlock()
	m.lastRead = time.Now()
	// Whole samples for both sides, so that they never change places.
	size := len(data) / frameBytes * frameBytes
	for at := 0; at < size; at += 4 {
		var sum float32
		for _, voice := range m.voices {
			sum += voice.next()
		}
		binary.LittleEndian.PutUint32(data[at:], math.Float32bits(min(max(sum, -1), 1)))
	}
	m.voices = slices.DeleteFunc(m.voices, func(voice *Voice) bool { return voice.isOver })
	return size, nil
}

func (v *Voice) next() float32 {
	if v.isOver {
		return 0
	}
	sample := v.samples[v.at] * v.volume
	v.taken++
	if v.at++; v.at == len(v.samples) {
		v.at = 0
		v.isOver = !v.repeats
	}
	return sample
}
