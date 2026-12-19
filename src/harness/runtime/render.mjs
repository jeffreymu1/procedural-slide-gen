import fs from "node:fs/promises";
import path from "node:path";
import {createRequire} from "node:module";
import {pathToFileURL} from "node:url";
const [file, out, ...pages] = process.argv.slice(2);
const require = createRequire(import.meta.url);
const modules = process.env.SLIDE_NODE_MODULES;
const options = modules ? {paths: [path.dirname(path.resolve(modules))]} : undefined;
const lib = require.resolve("@oai/artifact-tool", options);
const {PresentationFile, FileBlob} = await import(pathToFileURL(lib));
const deck = await PresentationFile.importPptx(await FileBlob.load(file));
for (const [i, page] of pages.entries()) {
  const slide = deck.slides.items[Number(page) - 1];
  if (!slide) throw Error("Missing page " + page);
  const png = await deck.export({slide, format:"png", scale:1});
  await fs.writeFile(path.join(out, String(i+1) + ".png"), new Uint8Array(await png.arrayBuffer()));
}
