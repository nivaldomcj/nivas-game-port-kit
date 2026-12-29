// Package sound plays the game's sounds on Oto, the library below
// Ebitengine's own audio package. That one ends the game when the computer
// has no sound device; here the game goes on in silence.
package sound

import (
	"errors"
	"io"
	"time"

	"github.com/ebitengine/oto/v3"
)

// Samples are played as 32-bit floats, left and right by turns, this many of
// each a second.
const (
	SampleRate = 44100
	channels   = 2
	frameBytes = channels * 4
)

// How much is read ahead, twice: by Oto and by the device. More is heard
// late after a click, less can crackle.
const readAhead = 20 * time.Millisecond

// A device that plays asks for more every few milliseconds.
const patience = time.Second

// Some devices, such as those over Bluetooth, take a moment to wake up.
const openingTime = 3 * time.Second

// Output is the computer's sound device, or silence without one.
type Output struct {
	mixer  mixer
	device backend // nil without one
	ready  <-chan struct{}
	opened time.Time
	err    error // why it couldn't be opened
}

type backend interface{ Err() error }

// Open opens the sound device, once in a program's life. It doesn't fail:
// HasDevice says whether there is one.
func Open() *Output { return open(openOto) }

// Silent is an output without a device, for tests.
func Silent() *Output { return &Output{err: errors.New("no sound is wanted")} }

func open(openDevice func(io.Reader) (backend, <-chan struct{}, error)) *Output {
	output := &Output{opened: time.Now()}
	output.device, output.ready, output.err = openDevice(&output.mixer)
	return output
}

// Problem is why nothing will be heard, or nil.
func (o *Output) Problem() error {
	if o.err != nil {
		return o.err
	}
	return o.device.Err()
}

// HasDevice tells whether what is played now can be heard: the device is
// there and takes what it is given. After Open that needs a moment. On a Mac
// a device can also stop for a while without a Problem.
func (o *Output) HasDevice() bool {
	if o.Problem() == nil {
		select {
		case <-o.ready:
			if o.mixer.isHeard() {
				return true
			}
		default:
		}
	}
	o.mixer.stopAll()
	return false
}

// IsOpening is true for the moment after Open in which the device may still
// come. What has to be heard from its beginning waits for that.
func (o *Output) IsOpening() bool {
	return !o.HasDevice() && o.Problem() == nil && time.Since(o.opened) < openingTime
}

// Play mixes a sound into what is heard, from now on, once or again and again.
// Without a device it is dropped, or all of them would come at once when the
// device does: the voice has then ended already.
func (o *Output) Play(samples []float32, repeats bool) *Voice {
	voice := &Voice{output: o, samples: samples, repeats: repeats, volume: 1}
	if len(samples) > 0 && o.HasDevice() {
		o.mixer.play(voice)
	} else {
		voice.isOver = true
	}
	return voice
}

type otoDevice struct {
	context *oto.Context
	player  *oto.Player
}

func (d otoDevice) Err() error {
	if err := d.context.Err(); err != nil {
		return err
	}
	return d.player.Err()
}

func openOto(source io.Reader) (backend, <-chan struct{}, error) {
	if !systemHasDevice() {
		return nil, nil, errors.New("no sound device")
	}
	context, ready, err := oto.NewContext(&oto.NewContextOptions{
		SampleRate:   SampleRate,
		ChannelCount: channels,
		Format:       oto.FormatFloat32LE,
		BufferSize:   readAhead,
	})
	if err != nil {
		return nil, nil, err
	}
	player := context.NewPlayer(source)
	player.SetBufferSize(int(readAhead*SampleRate/time.Second) * frameBytes)
	player.Play()
	return otoDevice{context, player}, ready, nil
}
