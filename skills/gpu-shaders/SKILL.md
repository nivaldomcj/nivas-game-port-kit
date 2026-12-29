---
name: gpu-shaders
description: Write or change a shader, a pipeline or anything else that talks to SDL3's GPU API. Use when adding a shader, changing what one reads, adding a blend or depth mode, or when a picture is black, mirrored, upside down or different between Metal, Vulkan and Direct3D 12.
---

# Shaders for SDL3's GPU API

This is for ports that draw with SDL3's GPU API, usually those of a game in 3D. A game of flat pictures needs none of it: SDL's 2D renderer or Ebitengine scales and draws them. Ebitengine has shaders of its own, written in Kage, which it translates for each system; nothing below holds for them.

Read the project's notes for this skill first: `AGENTS.md` says where they are (in the ports, the section "For the shared skills" of `docs/dev.md`). They name the project's shader folder, the script that compiles them, how to look at a picture, its axes and the lessons it learned.

One source in HLSL makes every version: compiled to SPIR-V (Vulkan) with `glslangValidator`, that to Metal's language with `spirv-cross`, and the same source to DXIL (Direct3D 12) with Microsoft's `dxc`, into one generated file that is committed, so that a player's build needs no shader tools.

## Change a shader

1. Edit the `.hlsl` file. A file is called `<Name>.vert.hlsl` or `<Name>.frag.hlsl` and has one function `main`.
2. Keep the C++ side in step: the structs sent with `SDL_PushGPUVertexUniformData` and `SDL_PushGPUFragmentUniformData`, the vertex attributes, and the counts of samplers and uniform buffers in `SDL_GPUShaderCreateInfo`. Nothing checks these against the shader. A wrong count or layout shows as a black or garbled picture, or as a message from the validation layer.
3. Compile them with the project's script and look at the picture.
4. Test what it draws: draw a small scene into memory and compare pixels, with a tolerance, because graphics processors round differently.
5. Look at it through Vulkan too, not only the system's own API. Metal and Vulkan should differ by no more than 1 or 2 of 255. Direct3D 12 needs Windows.

## Where things are bound

SDL fixes the register spaces, and a wrong one fails without a clear message:

| Stage    | Textures and samplers | Uniforms       |
| -------- | --------------------- | -------------- |
| vertex   | `space0`              | `space1`       |
| fragment | `space2`              | `space3`       |

- A texture and its sampler share a number: `register(t0, space2)` with `register(s0, space2)`.
- Vertex inputs are `TEXCOORD0`, `TEXCOORD1`...: the number is the attribute's `location`.
- The vertex shader's outputs and the fragment shader's inputs are listed in the same order with the same names.
- In Metal's version the function is called `main0`, because `spirv-cross` renames `main`. In SPIR-V it stays `main`.

## Numbers

- With `row_major` matrices used as `mul(vector, matrix)`, the C++ side sends rows, as Direct3D did.
- Use `float4` for everything in a uniform block. A `float3` followed by something else is padded in ways that are easy to get wrong in C++.
- SDL's screen space is the same on every backend: x and y from -1 to 1 with y up, z from 0 (near) to 1 (far). Textures start at the top left. Never flip anything for one backend only.

## What goes wrong

- **One colour per triangle.** `nointerpolation` takes the first corner's value on Metal, Vulkan and Direct3D 12, as Direct3D's flat shading did, so the order of a triangle's corners matters.
- **Lines instead of surfaces.** Many phones' Vulkan drivers can't draw lines in place of surfaces (`fillModeNonSolid`), and SDL then fills them without a word: a wireframe there needs a shader that leaves out each triangle's inside.
- **Shimmering in the distance.** An original without mipmaps shimmers too; it is not a bug in the shader.
- **Halves.** A color that falls exactly between two values is rounded up by one graphics processor and down by another: let a test expect a value that isn't a half.
- **Validation.** Debug builds should turn on SDL's debug mode and the system's validation. Read the program's output before guessing.
