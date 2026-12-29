// Sets lines of text in the lettering of the wordmark, as SVG. The wordmark gives the letters it has, letters.txt the rest.
const WORD = 'hemoglobine';
const CUT = {o:.75, '+':.5, '.':.25}; // The side of the square cut out of a worn cell

/** Letter -> its cells, as [x, y, sign]. */
function alphabet(blood, extra) {
  const rows = [...blood.matchAll(/^    "(.*)",?$/gm)].map(row => row[1]);
  const sign = (x, y) => rows[y]?.[x] ?? ' ';
  // Each connected piece of the grid is one letter. The dot of the i is a piece of its own.
  const seen = new Set(), pieces = [];
  for (let y = 0; y < rows.length; y++) for (let x = 0; x < rows[y].length; x++) {
    if (sign(x, y) === ' ' || seen.has(x + ',' + y)) continue;
    const cells = [], open = [[x, y]];
    seen.add(x + ',' + y);
    while (open.length) {
      const [a, b] = open.pop();
      cells.push([a, b, sign(a, b)]);
      for (let v = b - 1; v <= b + 1; v++) for (let u = a - 1; u <= a + 1; u++) {
        if (sign(u, v) === ' ' || seen.has(u + ',' + v)) continue;
        seen.add(u + ',' + v);
        open.push([u, v]);
      }
    }
    pieces.push(cells);
  }
  const bottom = cells => Math.max(...cells.map(cell => cell[1]));
  const dot = pieces.splice(pieces.findIndex(cells => bottom(cells) < 20), 1)[0];
  pieces.sort((a, b) => left(a) - left(b));
  if (pieces.length !== WORD.length) throw Error('The wordmark has ' + pieces.length + ' letters');
  pieces[WORD.indexOf('i')].push(...dot);
  const letters = new Map(pieces.map((cells, i) => [WORD[i], cells]));
  const lines = extra.split('\n').slice(2);
  for (let at = 0; at + 46 < lines.length; at += 47) {
    letters.set(lines[at], lines.slice(at + 1, at + 47).flatMap((row, y) => [...row].map((s, x) => [x, y, s]).filter(cell => cell[2] !== ' ')));
  }
  return letters;
}
const left = cells => Math.min(...cells.map(cell => cell[0]));

function outline(cells) {
  const from = left(cells), rows = new Map();
  for (const [x, y, sign] of cells) rows.set(y, [...rows.get(y) ?? [], [x - from, sign]]);
  let ink = '', cuts = '';
  for (const [y, row] of [...rows].sort((a, b) => a[0] - b[0])) {
    row.sort((a, b) => a[0] - b[0]);
    for (let i = 0, start = 0; i < row.length; i++) {
      const [x, sign] = row[i], side = CUT[sign];
      if (side) cuts += `M${x + .5 - side / 2} ${y + .5 - side / 2}h${side}v${side}h-${side}z`;
      if (row[i + 1]?.[0] === x + 1) continue;
      ink += `M${row[start][0]} ${y}H${x + 1}v1H${row[start][0]}z`;
      start = i + 1;
    }
  }
  return {width:Math.max(...cells.map(cell => cell[0])) - from + 1, path:ink + cuts};
}

export function headline(lines, blood, extra) {
  const letters = alphabet(blood, extra), made = new Map();
  return lines.map(line => {
    let x = 0, defs = '', uses = '';
    for (const letter of line) {
      if (letter === ' ') { x += 13; continue; }
      if (!made.has(letter)) {
        if (!letters.has(letter)) throw Error('No letter ' + letter);
        made.set(letter, outline(letters.get(letter)));
        defs += `<path id="letter-${letter}" d="${made.get(letter).path}"/>`;
      }
      uses += `<use href="#letter-${letter}" x="${x}"/>`;
      x += made.get(letter).width + 1;
    }
    return `<svg aria-hidden="true" viewBox="0 0 ${x - 1} 61" style="--cells:${x - 1}" fill-rule="evenodd"><defs>${defs}</defs>${uses}</svg>`;
  }).join('');
}
