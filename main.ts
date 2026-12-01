// Milo the Samoyed Pup — entry program.
//
// Writes the entry picture (a photorealistic portrait of a fluffy white
// Samoyed puppy in fresh snow, shipped beside this script as dog.png) to
// /output/entry.png, the path the make.fun grader reads.
//
// Run: node main.ts   (Node 22+, no dependencies)
import { existsSync, mkdirSync, readFileSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const PNG_SIGNATURE: readonly number[] = [
  0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a,
];
const OUTPUT_DIR = "/output";
const OUTPUT_FILE = join(OUTPUT_DIR, "entry.png");

function main(): void {
  const here = dirname(fileURLToPath(import.meta.url));
  const assetPath = join(here, "dog.png");
  if (!existsSync(assetPath)) {
    throw new Error(`picture asset missing: ${assetPath}`);
  }
  const bytes = readFileSync(assetPath);
  for (let i = 0; i < PNG_SIGNATURE.length; i++) {
    if (bytes[i] !== PNG_SIGNATURE[i]) {
      throw new Error("dog.png is not a PNG file (bad signature)");
    }
  }
  // IHDR chunk: width at bytes 16-19, height at bytes 20-23, big-endian.
  const width = bytes.readUInt32BE(16);
  const height = bytes.readUInt32BE(20);
  if (width === 0 || height === 0) {
    throw new Error("dog.png has zero width or height");
  }
  mkdirSync(OUTPUT_DIR, { recursive: true });
  writeFileSync(OUTPUT_FILE, bytes);
  // Read the output back and confirm it round-tripped byte for byte.
  const written = readFileSync(OUTPUT_FILE);
  if (written.length !== bytes.length || !written.equals(bytes)) {
    throw new Error(`${OUTPUT_FILE} did not round-trip correctly`);
  }
  console.log(`wrote ${OUTPUT_FILE} (${width}x${height}, ${bytes.length} bytes)`);
}

try {
  main();
} catch (error) {
  console.error(`error: ${error instanceof Error ? error.message : error}`);
  process.exitCode = 1;
}
