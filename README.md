# Migration Script Description

This script migrates a presentation (`.oot` format) from version 3.2/3.3 of 3DJuump and generates a new `.kiwi` file ready to be imported into your 4.x 3D Juump Infinite servers.

All contexts, structures, and relevant presentation data from the 3.2/3.3 file are preserved and mapped into their corresponding Kiwi equivalence.

# Migration Script Usage Guide

- `ootFilePath` can be both absolute or relative.
- `kiwiFilePath` can be both absolute or relative (ensure that it ends with `.kiwi` extension).
- The `targetProject` must exist on the server where the presentation will be migrated.
- `resizeMode` defaults to `True` if not specified.

## Requirements

- Python 3.x
- The input file must be an `.oot` file.
- Appropriate permissions to read the input file and write the output file in the corresponding directory.

---

## How to Run

```bash
python script.py <ootFilePath> <kiwiFilePath> <targetProject> [<resizeMode>]
```