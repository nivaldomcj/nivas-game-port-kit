# Good and Bad Tests

## Good Tests

**Integration-style**: Test through real interfaces, not mocks of internal parts.

```cpp
// GOOD: Tests observable behavior
TEST_CASE("a stalled frame runs at most the tick cap") {
  FixedTimestep timestep{10ms, 5};
  REQUIRE(timestep.Advance(2s) == 5);
  REQUIRE(timestep.Advance(0ms) == 0);
}
```

Characteristics:

- Tests behavior users/callers care about
- Uses public API only
- Survives internal refactors
- Describes WHAT, not HOW
- One logical assertion per test

The same in Go, where the test is a function beside the code (`package game_test`, so that it sees only what others see):

```go
func TestAStalledFrameRunsAtMostTheTickCap(t *testing.T) {
	timestep := game.NewTimestep(10*time.Millisecond, 5)
	if got := timestep.Advance(2 * time.Second); got != 5 {
		t.Errorf("%d ticks after a stall, want 5", got)
	}
}
```

And in C#, in a class with the name of what it tests:

```csharp
[Fact]
public void AStalledFrameRunsAtMostTheTickCap()
{
    var timestep = new FixedTimestep(TimeSpan.FromMilliseconds(10), mostTicks: 5);
    Assert.Equal(5, timestep.Advance(TimeSpan.FromSeconds(2)));
}
```

The other examples are in C++; what they show holds in Go and C# as well.

## Bad Tests

**Implementation-detail tests**: Coupled to internal structure.

```cpp
// BAD: Tests implementation details
TEST_CASE("Advance stores the remainder in pending") {
  FixedTimestep timestep{10ms, 5};
  timestep.Advance(25ms);
  REQUIRE(FixedTimestepTestAccess::Pending(timestep) == 5ms);
}
```

Red flags:

- Mocking internal collaborators
- Testing private members (in C++ friend test classes and `#define private public`; in Go a test inside the package that reaches for unexported fields where the exported functions would do; in C# reflection, or `InternalsVisibleTo` for more than a seam)
- Asserting on call counts/order
- Test breaks when refactoring without behavior change
- Test name describes HOW not WHAT
- Verifying through external means instead of interface

```cpp
// BAD: Bypasses interface to verify
TEST_CASE("Save writes the best time at byte 12") {
  SaveFile::Write(path, SaveData{.bestTime = 61'250ms});
  REQUIRE(ReadBytes(path)[12] == 0x42);
}

// GOOD: Verifies through interface
TEST_CASE("a saved best time loads back") {
  SaveFile::Write(path, SaveData{.bestTime = 61'250ms});
  REQUIRE(SaveFile::Read(path).bestTime == 61'250ms);
}
```

When the byte layout itself is the contract (a format the original game reads), test it against a file from the player's copy of the original, read at test time and skipped when absent (never a copy committed as a fixture), not against offsets copied from our own code.

**Tautological tests**: Expected value restates the implementation, so the test passes by construction.

```cpp
// BAD: Expected value is recomputed the way the code computes it
TEST_CASE("the total time sums the level times") {
  const std::array levels{20ms, 30ms};
  const auto expected = levels[0] + levels[1];
  REQUIRE(TotalTime(levels) == expected);
}

// GOOD: Expected value is an independent, known literal
TEST_CASE("the total time sums the level times") {
  REQUIRE(TotalTime(std::array{20ms, 30ms}) == 50ms);
}
```
