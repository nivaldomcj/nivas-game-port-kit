// Licenses keeps the licenses of all that the game is built from in
// THIRD-PARTY-LICENSES.md: Go itself and every module that ends up in the
// program on one of the systems.
//
//	licenses check|write <file> <the module's folder> <package of the program>
package main

import (
	"encoding/json"
	"errors"
	"fmt"
	"io"
	"maps"
	"os"
	"os/exec"
	"path/filepath"
	"regexp"
	"slices"
	"strings"
)

var systems = []string{"darwin/arm64", "darwin/amd64", "windows/amd64", "linux/amd64", "linux/arm64"}

const (
	begin = "<!-- Written by tools/licenses; change nothing by hand from here -->\n"
	end   = "<!-- to here. -->\n"
)

var licenseName = regexp.MustCompile(`(?i)^(licen[sc]e|notice|copying|copyright)([._-].*)?$`)

func main() {
	if len(os.Args) != 5 || (os.Args[1] != "check" && os.Args[1] != "write") {
		fmt.Fprintln(os.Stderr, "usage: licenses check|write <file> <module's folder> <package>")
		os.Exit(2)
	}
	if err := run(os.Args[1] == "write", os.Args[2], os.Args[3], os.Args[4]); err != nil {
		fmt.Fprintln(os.Stderr, "licenses:", err)
		os.Exit(1)
	}
}

func run(isWriting bool, file, module, program string) error {
	// The list names Go's version: the one of the builds, not a newer one that
	// may be installed.
	version, err := goVersion(filepath.Join(module, "go.mod"))
	if err != nil {
		return err
	}
	if err := os.Setenv("GOTOOLCHAIN", "go"+version); err != nil {
		return err
	}
	data, err := os.ReadFile(file)
	if err != nil {
		return err
	}
	parts, err := partsOf(module, program)
	if err != nil {
		return err
	}
	section, err := write(parts)
	if err != nil {
		return err
	}
	updated, err := replaceSection(string(data), section)
	switch {
	case err != nil:
		return fmt.Errorf("%s: %w", file, err)
	case updated == string(data):
		return nil
	case isWriting:
		return os.WriteFile(file, []byte(updated), 0o644)
	}
	return fmt.Errorf("%s isn't what the program is built from now: run `%s`", file,
		strings.Join(append([]string{"licenses", "write"}, os.Args[2:]...), " "))
}

var goLine = regexp.MustCompile(`(?m)^go (\S+)$`)

func goVersion(file string) (string, error) {
	data, err := os.ReadFile(file)
	if err != nil {
		return "", err
	}
	found := goLine.FindSubmatch(data)
	if found == nil {
		return "", fmt.Errorf("%s names no version of Go", file)
	}
	return string(found[1]), nil
}

// A part is something of others in the program, with its folder and those of
// its packages that are used.
type part struct {
	name, version, root string
	folders             map[string]bool
}

func partsOf(module, program string) ([]*part, error) {
	parts := map[string]*part{}
	for _, system := range systems {
		name, processor, _ := strings.Cut(system, "/")
		list := exec.Command("go", "list", "-deps", "-json=Dir,Module,Standard", program)
		list.Dir = module
		list.Env = append(os.Environ(), "CGO_ENABLED=0", "GOOS="+name, "GOARCH="+processor)
		list.Stderr = os.Stderr
		output, err := list.Output()
		if err != nil {
			return nil, fmt.Errorf("go list for %s: %w", system, err)
		}
		for decoder := json.NewDecoder(strings.NewReader(string(output))); ; {
			var used struct {
				Dir      string
				Standard bool
				Module   *struct {
					Path, Version, Dir string
					Main               bool
				}
			}
			if err := decoder.Decode(&used); errors.Is(err, io.EOF) {
				break
			} else if err != nil {
				return nil, err
			}
			if used.Standard || used.Module == nil || used.Module.Main {
				continue
			}
			from := used.Module
			if parts[from.Path] == nil {
				parts[from.Path] = &part{from.Path, from.Version, from.Dir, map[string]bool{}}
			}
			parts[from.Path].folders[used.Dir] = true
		}
	}
	environment := exec.Command("go", "env", "GOROOT", "GOVERSION")
	environment.Dir = module
	golang, err := environment.Output()
	if err != nil {
		return nil, err
	}
	root, version, _ := strings.Cut(strings.TrimSpace(string(golang)), "\n")
	// Homebrew keeps Go's license one folder higher.
	if _, err := os.Stat(filepath.Join(root, "LICENSE")); err != nil {
		root = filepath.Dir(root)
	}
	all := []*part{{"Go", strings.TrimPrefix(version, "go"), root, nil}}
	for _, name := range slices.Sorted(maps.Keys(parts)) {
		all = append(all, parts[name])
	}
	return all, nil
}

// write puts each part under a heading, with its licenses. The same text
// stands only once.
func write(parts []*part) (string, error) {
	var text strings.Builder
	first := map[string]string{}
	for _, part := range parts {
		title := part.name + " " + part.version
		fmt.Fprintf(&text, "\n### %s\n", title)
		names, err := licenseFiles(part)
		if err != nil {
			return "", err
		}
		if len(names) == 0 {
			return "", fmt.Errorf("%s has no license file in %s", title, part.root)
		}
		for _, name := range names {
			data, err := os.ReadFile(filepath.Join(part.root, name))
			if err != nil {
				return "", err
			}
			license := tidy(string(data))
			if before, isKnown := first[license]; isKnown {
				fmt.Fprintf(&text, "\n`%s`: the same text as under %s.\n", filepath.ToSlash(name), before)
				continue
			}
			first[license] = title
			fence := "```"
			for strings.Contains(license, fence) {
				fence += "`"
			}
			fmt.Fprintf(&text, "\n`%s`:\n\n%stext\n%s%s\n", filepath.ToSlash(name), fence, license, fence)
		}
	}
	return text.String() + "\n", nil
}

// licenseFiles finds them in a part's own folder, and in the folders of its
// used packages up to there: some hold code of others.
func licenseFiles(p *part) ([]string, error) {
	folders := map[string]bool{p.root: true}
	for folder := range p.folders {
		for ; folder != p.root && strings.HasPrefix(folder, p.root); folder = filepath.Dir(folder) {
			folders[folder] = true
		}
	}
	var names []string
	for folder := range folders {
		entries, err := os.ReadDir(folder)
		if err != nil {
			return nil, err
		}
		for _, entry := range entries {
			if entry.Type().IsRegular() && licenseName.MatchString(entry.Name()) {
				name, err := filepath.Rel(p.root, filepath.Join(folder, entry.Name()))
				if err != nil {
					return nil, err
				}
				names = append(names, name)
			}
		}
	}
	slices.Sort(names)
	return names, nil
}

// tidy keeps the words and the lines, without spaces at their ends.
func tidy(text string) string {
	lines := strings.Split(strings.ReplaceAll(text, "\r\n", "\n"), "\n")
	for i, line := range lines {
		lines[i] = strings.TrimRight(line, " \t\f")
	}
	return strings.Trim(strings.Join(lines, "\n"), "\n") + "\n"
}

func replaceSection(text, section string) (string, error) {
	before, rest, hasBegin := strings.Cut(text, begin)
	_, after, hasEnd := strings.Cut(rest, end)
	if !hasBegin || !hasEnd {
		return "", errors.New("the marks around the written part are missing")
	}
	return before + begin + section + end + after, nil
}
