// Package rules holds the game's rules and state, and nothing else: no
// pictures, no files, no clock. Its tests run it with plain values, and the
// same start and the same steps give the same game on every system.
//
// So it counts in whole numbers, takes its random numbers from a source it
// is given, and doesn't depend on the order of a map. tools/pure checks it.
package rules
