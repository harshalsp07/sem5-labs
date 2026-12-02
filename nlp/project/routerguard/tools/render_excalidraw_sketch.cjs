/* Same element geometry + RoughJS seeds + Virgil; no slide-layout substitute. */
const fs = require("node:fs");
const path = require("node:path");
const { createRequire } = require("node:module");
const [input, output, prefix] = process.argv.slice(2);
const rough = createRequire(path.join(prefix, "bootstrap.cjs"))("roughjs");
const gen = rough.generator();
const scene = JSON.parse(fs.readFileSync(input, "utf8"));
const font = fs.readFileSync(path.join(path.dirname(input), "assets/Virgil-Regular.woff2")).toString("base64");
const escape = s => String(s).replaceAll("&", "&amp;").replaceAll("<", "&lt;").replaceAll(">", "&gt;").replaceAll('"', "&quot;");
const svg = [
  '<svg xmlns="http://www.w3.org/2000/svg" width="5000" height="3700" viewBox="0 0 5000 3700">',
  `<style>@font-face{font-family:Virgil;src:url(data:font/woff2;base64,${font}) format("woff2")}</style>`,
  '<rect width="5000" height="3700" fill="white"/>',
];
function paths(drawable, dashed) {
  for (const p of gen.toPaths(drawable)) {
    svg.push(`<path d="${escape(p.d)}" stroke="${p.stroke}" stroke-width="${p.strokeWidth}" fill="${p.fill || "none"}"${dashed ? ' stroke-dasharray="10 9"' : ""}/>`);
  }
}
for (const e of scene.elements) {
  const x=e.x, y=e.y, w=e.width, h=e.height;
  const options={seed:e.seed,roughness:e.roughness,stroke:e.strokeColor,strokeWidth:e.strokeWidth,
    fill:e.backgroundColor==="transparent"?undefined:e.backgroundColor,
    fillStyle:e.fillStyle,hachureGap:9,fillWeight:1.4};
  const rotated=Boolean(e.angle);
  if (rotated) svg.push(`<g transform="rotate(${e.angle*180/Math.PI} ${x+w/2} ${y+h/2})">`);
  if (e.type==="rectangle") paths(gen.rectangle(x,y,w,h,options));
  else if (e.type==="ellipse") paths(gen.ellipse(x+w/2,y+h/2,w,h,options));
  else if (e.type==="text") {
    e.text.split("\n").forEach((line,i)=>{
      svg.push(`<text x="${x}" y="${y+e.fontSize*0.92+i*e.fontSize*e.lineHeight}" font-family="Virgil" font-size="${e.fontSize}" fill="${e.strokeColor}">${escape(line)}</text>`);
    });
  } else if (["line","arrow","freedraw"].includes(e.type)) {
    const points=e.points.map(([dx,dy])=>[x+dx,y+dy]);
    const drawable=e.roundness && points.length>2
      ? gen.curve(points,options)
      : gen.linearPath(points,options);
    paths(drawable,e.strokeStyle==="dashed");
    if (e.type==="arrow" && e.endArrowhead==="arrow") {
      const a=points.at(-2),b=points.at(-1),angle=Math.atan2(b[1]-a[1],b[0]-a[0]);
      const len=22,spread=0.45;
      paths(gen.linearPath([
        [b[0]-len*Math.cos(angle-spread),b[1]-len*Math.sin(angle-spread)],
        b,
        [b[0]-len*Math.cos(angle+spread),b[1]-len*Math.sin(angle+spread)],
      ],options));
    }
  }
  if (rotated) svg.push("</g>");
}
svg.push("</svg>");
fs.writeFileSync(output,svg.join("\n"));
