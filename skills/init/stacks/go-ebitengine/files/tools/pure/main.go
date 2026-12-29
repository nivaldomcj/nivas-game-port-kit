// Pure refuses code in the rules' package that could make a played game go
// differently on two systems, or that needs more than plain values: decimals,
// files, the clock, Go's own random numbers, the order of a map.
//
//	pure <import path of the package> <its folder>
package main

import (
	"fmt"
	"go/ast"
	"go/importer"
	"go/parser"
	"go/token"
	"go/types"
	"io/fs"
	"os"
	"path/filepath"
	"slices"
	"strconv"
	"strings"
)

// What the rules may import besides their own packages.
var allowedImports = []string{
	"cmp", "errors", "fmt", "iter", "math/bits", "slices", "strconv", "strings",
}

func main() {
	if len(os.Args) != 3 {
		fmt.Fprintln(os.Stderr, "usage: pure <import path> <folder>")
		os.Exit(2)
	}
	found, err := check(os.Args[1], os.Args[2])
	if err != nil {
		fmt.Fprintln(os.Stderr, "pure:", err)
		os.Exit(2)
	}
	for _, problem := range found {
		fmt.Fprintln(os.Stderr, problem)
	}
	if len(found) > 0 {
		os.Exit(1)
	}
}

// check looks at the package in the folder and at all below it, but not at
// their tests.
func check(own, root string) ([]string, error) {
	var found []string
	packages := 0
	err := filepath.WalkDir(root, func(folder string, entry fs.DirEntry, err error) error {
		if err != nil || !entry.IsDir() {
			return err
		}
		names, err := filepath.Glob(filepath.Join(folder, "*.go"))
		if err != nil {
			return err
		}
		files := token.NewFileSet()
		var parsed []*ast.File
		for _, name := range names {
			if strings.HasSuffix(name, "_test.go") {
				continue
			}
			file, err := parser.ParseFile(files, name, nil, parser.SkipObjectResolution)
			if err != nil {
				return err
			}
			parsed = append(parsed, file)
		}
		if len(parsed) > 0 {
			packages++
			found = append(found, impurities(own, files, parsed)...)
		}
		return nil
	})
	if err == nil && packages == 0 {
		err = fmt.Errorf("no package in %s", root)
	}
	return found, err
}

// impurities names what in a package could make two systems disagree.
func impurities(own string, files *token.FileSet, parsed []*ast.File) []string {
	if len(parsed) == 0 {
		return nil
	}
	var found []string
	report := func(at token.Pos, format string, a ...any) {
		found = append(found, fmt.Sprintf("%s: %s", files.Position(at), fmt.Sprintf(format, a...)))
	}
	for _, file := range parsed {
		for _, used := range file.Imports {
			path, _ := strconv.Unquote(used.Path.Value)
			isOwn := path == own || strings.HasPrefix(path, own+"/")
			if !isOwn && !slices.Contains(allowedImports, path) {
				report(used.Pos(), "imports %q", path)
			}
		}
	}
	info := types.Info{Types: map[ast.Expr]types.TypeAndValue{}, Defs: map[*ast.Ident]types.Object{}}
	config := types.Config{Importer: importer.ForCompiler(files, "source", nil)}
	if _, err := config.Check("rules", files, parsed, &info); err != nil {
		report(parsed[0].Pos(), "can't be checked: %v", err)
	}
	for _, file := range parsed {
		ast.Inspect(file, func(node ast.Node) bool {
			switch node := node.(type) {
			case *ast.GoStmt:
				report(node.Pos(), "starts a goroutine")
			case *ast.SelectStmt:
				report(node.Pos(), "select takes any case that is ready")
			case *ast.RangeStmt:
				if of := info.TypeOf(node.X); of != nil && canBeMap(of) {
					report(node.Pos(), "depends on the order of a map")
				}
			}
			if expression, ok := node.(ast.Expr); ok {
				if of := info.TypeOf(expression); of != nil && isFloat(of) {
					report(node.Pos(), "%s: the rules count in whole numbers", types.Default(of))
				}
			}
			return true
		})
	}
	return found
}

// canBeMap also looks at what a generic function's type may stand for.
func canBeMap(of types.Type) bool {
	switch of := of.Underlying().(type) {
	case *types.Map:
		return true
	case *types.Interface:
		for i := range of.NumEmbeddeds() {
			switch part := of.EmbeddedType(i).(type) {
			case *types.Union:
				for j := range part.Len() {
					if canBeMap(part.Term(j).Type()) {
						return true
					}
				}
			default:
				if canBeMap(part) {
					return true
				}
			}
		}
	}
	return false
}

func isFloat(of types.Type) bool {
	basic, ok := of.Underlying().(*types.Basic)
	return ok && basic.Info()&(types.IsFloat|types.IsComplex) != 0
}
