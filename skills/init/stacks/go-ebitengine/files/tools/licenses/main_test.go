package main

import (
	"os"
	"path/filepath"
	"strings"
	"testing"
)

func put(t *testing.T, name, text string) {
	t.Helper()
	if err := os.MkdirAll(filepath.Dir(name), 0o755); err != nil {
		t.Fatal(err)
	}
	if err := os.WriteFile(name, []byte(text), 0o644); err != nil {
		t.Fatal(err)
	}
}

func TestEachPartHasItsLicensesAndTheSameTextOnce(t *testing.T) {
	root := t.TempDir()
	put(t, filepath.Join(root, "a/LICENSE"), "May be used.  \r\n")
	put(t, filepath.Join(root, "a/inner/deep/NOTICE.md"), "```\nof others\n```\n")
	put(t, filepath.Join(root, "a/unused/LICENSE"), "never seen\n")
	put(t, filepath.Join(root, "a/licenses.go"), "not a license\n")
	put(t, filepath.Join(root, "b/COPYING"), "May be used.\n")
	a := &part{"a", "v1", filepath.Join(root, "a"), map[string]bool{filepath.Join(root, "a/inner/deep"): true}}
	b := &part{"b", "v2", filepath.Join(root, "b"), nil}
	got, err := write([]*part{a, b})
	if err != nil {
		t.Fatal(err)
	}
	want := "\n### a v1\n\n`LICENSE`:\n\n```text\nMay be used.\n```\n" +
		"\n`inner/deep/NOTICE.md`:\n\n````text\n```\nof others\n```\n````\n" +
		"\n### b v2\n\n`COPYING`: the same text as under a v1.\n\n"
	if got != want {
		t.Errorf("got %s\nwant %s", got, want)
	}
}

func TestAPartWithoutALicenseIsRefused(t *testing.T) {
	_, err := write([]*part{{"a", "v1", t.TempDir(), nil}})
	if err == nil || !strings.Contains(err.Error(), "a v1 has no license") {
		t.Error(err)
	}
}

func TestTheVersionOfGoIsTheOneInGoMod(t *testing.T) {
	name := filepath.Join(t.TempDir(), "go.mod")
	put(t, name, "module x\n\ngo 1.2.3\n\nrequire y v1.0.0\n")
	if got, err := goVersion(name); err != nil || got != "1.2.3" {
		t.Error(got, err)
	}
	put(t, name, "module x\n")
	if _, err := goVersion(name); err == nil {
		t.Error("a go.mod without a version is taken")
	}
}

func TestOnlyTheWrittenPartIsReplaced(t *testing.T) {
	got, err := replaceSection("ours\n"+begin+"old\n"+end+"ours too\n", "new\n")
	if err != nil || got != "ours\n"+begin+"new\n"+end+"ours too\n" {
		t.Error(got, err)
	}
	if _, err := replaceSection("no marks\n", "new\n"); err == nil {
		t.Error("a file without the marks is taken")
	}
}
