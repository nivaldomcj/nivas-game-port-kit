# When to Mock

Mock at **system boundaries** only. In this project those are:

- The platform layer (SDL, Ebitengine): the window, the GPU, input devices, audio
- Time: the frame clock
- The file system: the player's copy of the game, save files
- Randomness

Don't mock:

- Your own classes/modules
- Internal collaborators
- Anything you control

## Designing for Mockability

At system boundaries, design interfaces that are easy to replace in a test:

### 1. Pass the boundary in as plain data

Hand the game logic what the boundary produced, rather than letting it ask the boundary itself:

```cpp
// Easy to test: the caller measures the frame and passes it in
int FixedTimestep::Advance(std::chrono::nanoseconds frameTime);

// Hard to test: the logic reads the clock itself
int FixedTimestep::Advance() {
  const auto now = SDL_GetTicksNS();
  // ...
}
```

The same goes for input (pass the frame's input state, not an event queue or a call to `ebiten.IsKeyPressed`) and for the game's files (pass bytes or a path, not a hard-coded location).

### 2. Keep each boundary narrow

When a real dependency must be replaced, give it one small interface with one function per operation, so a fake returns one specific shape:

```cpp
// GOOD: Each operation can be faked on its own
class GameFiles {
public:
  virtual ~GameFiles() = default;
  virtual std::vector<std::byte> ReadModel(std::string_view name) = 0;
  virtual std::vector<std::byte> ReadSound(std::string_view name) = 0;
};

// BAD: One generic call means conditional logic inside every fake
class GameFiles {
public:
  virtual ~GameFiles() = default;
  virtual std::vector<std::byte> Read(std::string_view kind,
                                      std::string_view name) = 0;
};
```

In Go the side that uses the boundary declares the interface, only as large as its own need, and the real type fits without knowing of it:

```go
// In the package that shows a video. The real one is the sound's voice; a test's
// has a clock that is set by hand, and can be lost in the middle.
type soundTrack interface {
	IsPlaying() bool
	Position() time.Duration
}
```

The narrow approach means:

- Each fake returns one specific shape
- No conditional logic in test setup
- Easier to see which operations a test exercises
- Type safety per operation
