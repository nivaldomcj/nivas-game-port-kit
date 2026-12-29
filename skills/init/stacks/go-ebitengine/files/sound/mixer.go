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
	voices   [][]float32 // what is left of each sound
	lastRead time.Time
}

func (m *mixer) isHeard() bool {
	m.mutex.Lock()
	defer m.mutex.Unlock()
	if time.Since(m.lastRead) < patience {
		return true
	}
	m.voices = nil
	return false
}

func (m *mixer) play(samples []float32) {
	m.mutex.Lock()
	defer m.mutex.Unlock()
	m.voices = append(m.voices, samples)
}

func (m *mixer) Read(data []byte) (int, error) {
	m.mutex.Lock()
	defer m.mutex.Unlock()
	m.lastRead = time.Now()
	// Whole samples for both sides, so that they never change places.
	size := len(data) / frameBytes * frameBytes
	for at := 0; at < size; at += 4 {
		var sum float32
		for i, voice := range m.voices {
			if len(voice) > 0 {
				sum += voice[0]
				m.voices[i] = voice[1:]
			}
		}
		binary.LittleEndian.PutUint32(data[at:], math.Float32bits(min(max(sum, -1), 1)))
	}
	m.voices = slices.DeleteFunc(m.voices, func(voice []float32) bool { return len(voice) == 0 })
	return size, nil
}
