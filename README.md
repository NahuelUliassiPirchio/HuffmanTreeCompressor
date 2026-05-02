# Huffman Tree Compressor

A from-scratch C++ implementation of a [Huffman coding](https://en.wikipedia.org/wiki/Huffman_coding) file compressor and decompressor, originally built as a university Data Structures assignment and later restored as a portfolio project.

The program reads a file, builds a Huffman tree from its byte frequencies, and produces a `.huf` file containing the dictionary plus the bit-packed payload. Running the binary again on the `.huf` file restores the original byte-for-byte.

## Highlights

- **No third-party libraries.** Every data structure (lists, stacks, arrays, maps, bit reader/writer) is implemented from scratch as a templated header-only TAD ("Tipo Abstracto de Datos") under `src/biblioteca/`.
- **Bit-level I/O.** Custom `BitReader` / `BitWriter` types handle sub-byte reads and writes, including byte alignment and flushing.
- **Works on text and binary files.** Tested with plain text, source code, and the program's own executable.
- **Lossless round-trip.** Decompressing a `.huf` file produces a file with the same SHA-256 hash as the original.

## Repository layout

```
src/
  TP Huffman.cpp           # entry point: comprimir / descomprimir
  JsonExporter.hpp         # --export flag: dumps algorithm steps to JSON
  Bit.hpp                  # small helper (getBit)
  biblioteca/
    funciones/             # generic helpers (strings, files, lists, arrays, tokens)
    tads/                  # custom data structures (List, Stack, Array, Map, ...)
      BitReader.hpp        # read bits from a FILE*
      BitWriter.hpp        # write bits to a FILE*
      huffman/
        HuffmanSetup.hpp   # tree node + iterative pre-order traversal
animation/
  huffman.py               # Manim animation that consumes the JSON export
Makefile                   # one-line build
```

## Build

Requires a C++17-capable compiler (`g++` 7+, `clang++` 7+, or MSVC 19+).

```bash
make
```

This produces `build/huffman` (or `build/huffman.exe` on Windows). To build manually:

```bash
g++ -O2 -Wall -std=c++17 -o build/huffman "src/TP Huffman.cpp"
```

## Usage

```bash
# Compress: any file that does NOT end in .huf gets compressed, producing <name>.huf
./build/huffman path/to/file.txt
# -> path/to/file.txt.huf

# Decompress: any file ending in .huf is decompressed, restoring the original
./build/huffman path/to/file.txt.huf
# -> path/to/file.txt
```

### Example

```bash
$ make
$ echo "the quick brown fox jumps over the lazy dog" > sample.txt
$ ./build/huffman sample.txt
$ ls -l sample.*
-rw-r--r-- sample.txt        44 bytes
-rw-r--r-- sample.txt.huf    62 bytes        # small files have header overhead
$ rm sample.txt
$ ./build/huffman sample.txt.huf
$ cat sample.txt
the quick brown fox jumps over the lazy dog
```

For larger inputs the savings become visible:

| Input                       | Original  | Compressed | Ratio  |
| --------------------------- | --------: | ---------: | -----: |
| Repeated Lorem Ipsum (30KB) |    30,000 |     15,606 |  ~52%  |
| `huffman.exe` (binary)      |   186,655 |    134,354 |  ~72%  |

## Visualization

The `--export` flag makes the compressor dump every algorithm step (frequency table, tree merges, code table, encoded input) to a JSON file. A [Manim](https://www.manim.community/) script then consumes that JSON to produce a fully animated video.

### Requirements

```bash
pip install manim
```

### Render

```bash
# 1. Build the compressor (if not already done)
make

# 2. Export algorithm steps for your input file
echo "abracadabra" > demo.txt
./build/huffman --export animation/steps.json demo.txt

# 3. Render (low quality for a quick preview, high quality for the final video)
cd animation
manim -pql huffman.py HuffmanAnimation   # 480p preview
manim -pqh huffman.py HuffmanAnimation   # 1080p60 final
```

The video is written to `animation/media/videos/huffman/<quality>/HuffmanAnimation.mp4`.

The animation covers six phases: input message display → frequency counting → leaf nodes appear → tree construction (with 0/1 edge labels) → Huffman codes → encoding (char-by-char, bits colored by character) → decoding (bit-by-bit tree traversal).

Use a short input (≤ 20 unique characters) for a readable tree.

## File format (`.huf`)

```
+-----------------------+
|  cantHojas (1 byte)   |   # number of distinct bytes in the dictionary
|                       |   # 0 is interpreted as 256 (full alphabet case)
+-----------------------+
|  for each leaf:       |
|    char  (1 byte)     |   # the original byte
|    lcod  (1 byte)     |   # length of its Huffman code in bits
|    code bits (padded  |   # the actual code, padded to a whole byte
|    to next multiple   |
|    of 8 with zeros)   |
+-----------------------+
|  lonOri  (4 bytes)    |   # original file length, little-endian
+-----------------------+
|  payload              |   # bit-packed encoded content of the input
+-----------------------+
```

## Algorithm

1. **Frequency count** — read every byte of the input and count occurrences in a 256-slot table.
2. **Build sorted list** — wrap each non-zero byte as a `HuffmanTreeInfo` node and insert it into a list ordered by frequency.
3. **Build the tree** — repeatedly take the two front nodes, merge them under a new parent whose frequency is the sum, and re-insert the parent into the ordered list. The final remaining node is the root.
4. **Generate codes** — walk the tree iteratively (with two parallel stacks: one for nodes, one for the current code prefix) and assign a bit-string to each leaf.
5. **Emit output** — write the dictionary header, the original length, and the bit-packed payload using `BitWriter`.

Decompression reverses these steps using `BitReader` to walk the rebuilt tree one bit at a time.

## Notes

This codebase originally had a few bugs (uninitialized off-by-one in `BitWriter`, a `fileSize` that left the file pointer at EOF, an overflow when the input used all 256 byte values, and a misordered read in the tree reconstructor). They are documented in the commit history. The TAD library is intentionally minimalistic and follows the style of the course it was written for, rather than idiomatic modern C++.
