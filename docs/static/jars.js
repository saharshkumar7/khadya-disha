"use strict";
/* The shelf of pickle jars: small, medium and large stand for the three licence levels.
   The jar that matches the business is full; the others are empty. */
const JAR = [
  { fill: "#7fae1f", dark: "#5c8512", lite: "#b4d64f", cloth: "#d7301f", dot: "#ffd84d" },
  { fill: "#d7301f", dark: "#a31c10", lite: "#f4694f", cloth: "#1f7a52", dot: "#ffe9a6" },
  { fill: "#8f3d10", dark: "#642706", lite: "#c56a2b", cloth: "#e8467c", dot: "#fff0c2" },
];
const safe = (s) => String(s).replace(/[&<>"]/g, (c) => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" })[c]);
let jarId = 0;
function jarSvg(i, full, lines) {
  const c = JAR[i], id = `j${++jarId}`;
  const bits = [[48, 226, 26, 15, -20], [86, 232, 30, 14, 12], [128, 224, 27, 16, -8], [154, 206, 20, 13, 30], [44, 198, 20, 12, 25], [60, 122, 24, 12, 18], [98, 116, 30, 12, -10], [138, 122, 25, 13, 16], [160, 142, 16, 11, -30], [38, 146, 15, 11, 40]];
  const body = "M40 80C24 90 20 104 20 120v90c0 24 12 34 36 34h88c24 0 36-10 36-34v-90c0-16-4-30-20-40z";
  const text = lines.map((l, n) => `<text x="100" y="${(lines.length === 1 ? 176 : 164) + n * 25}" font-size="${n ? 15 : lines[0].length > 12 ? 17 : 20}" font-weight="${n ? 600 : 700}" text-anchor="middle" fill="${n ? "#4a5b52" : "#12352a"}">${safe(l)}</text>`).join("");
  return `<svg viewBox="0 0 200 252" preserveAspectRatio="xMidYMax meet" class="jar${full ? " full" : ""}" aria-hidden="true"><defs><clipPath id="${id}"><path d="${body}"/></clipPath></defs>
<ellipse cx="104" cy="246" rx="82" ry="7" fill="#12352a" opacity=".22"/>
<path d="${body}" fill="#fff" opacity="${full ? 0.75 : 0.45}"/>
${full ? `<g clip-path="url(#${id})"><path d="M0 106q25-9 50 0t50 0 50 0 50 0v150H0z" fill="${c.fill}"/>${bits.map(([x, y, a, b, r], n) => `<ellipse cx="${x}" cy="${y}" rx="${a * 0.72}" ry="${b * 0.72}" transform="rotate(${r} ${x} ${y})" fill="${n % 2 ? c.lite : c.dark}"/>`).join("")}<path d="M150 70h50v190h-50q16-90 0-190z" fill="${c.dark}" opacity=".4"/></g>` : ""}
<path d="${body}" fill="none" stroke="#12352a" stroke-width="3.5" opacity="${full ? 1 : 0.55}"/>
<path d="M34 118c0-10 3-18 10-24M33 132v60" stroke="#fff" stroke-width="7" stroke-linecap="round" fill="none" opacity=".85"/>
<g opacity="${full ? 1 : 0.5}"><path d="M42 62C60 30 140 30 158 62l14 22c-9 9-17 8-24 1-8 8-17 8-24 0-8 8-17 8-24 0-8 8-17 8-24 0-8 8-17 8-24 0-8 7-16 7-22-1z" fill="${c.cloth}" stroke="#12352a" stroke-width="3.5" stroke-linejoin="round"/>
${[[70, 52], [92, 45], [116, 46], [136, 55], [80, 74], [104, 72], [128, 75], [54, 76], [150, 77]].map(([x, y]) => `<circle cx="${x}" cy="${y}" r="3.4" fill="${c.dot}"/>`).join("")}
<path d="M42 63q58 13 116 0" fill="none" stroke="#f2e2b8" stroke-width="6"/><path d="M42 63q58 13 116 0" fill="none" stroke="#12352a" stroke-width="1.5" stroke-dasharray="3 4"/></g>
<g><rect x="33" y="${lines.length === 1 ? 146 : 138}" width="134" height="${lines.length === 1 ? 48 : 64}" rx="7" fill="#fff" stroke="#12352a" stroke-width="2.5"/>${text}</g></svg>`;
}
/* jars: [{full, lines, tag}], marker/was: 0-100 along the shelf edge */
function shelfHtml(jars, marker, was) {
  return `<div class="jars">${jars.map((j, i) => `<div class="slot s${i}${j.full ? " on" : ""}">${jarSvg(i, j.full, j.lines)}</div>`).join("")}</div>
<div class="plank">${jars.map((j) => `<span class="price${j.full ? " on" : ""}">${safe(j.tag)}</span>`).join("")}</div>
${marker ? `<div class="scale">${was == null ? "" : `<i class="was" style="left:${was}%"></i>`}<i class="now" style="left:${marker.at}%;width:${marker.span}%"></i><b style="left:${Math.min(86, Math.max(14, marker.at + marker.span / 2))}%">${safe(marker.text)}</b></div>` : ""}`;
}
