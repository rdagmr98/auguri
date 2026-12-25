// node build.mjs: compila app.js e rigenera le pagine con altra firma da index.html
import { buildSync } from 'esbuild'
import { mkdirSync, readFileSync, writeFileSync } from 'node:fs'
buildSync({ entryPoints: ['main.js'], bundle: true, minify: true, target: 'es2020', outfile: 'app.js' })
buildSync({ entryPoints: ['2027/main.js'], bundle: true, minify: true, target: 'es2020', outfile: '2027/app.js' })
for (const nome of ['Beatrice']) {
  const id = nome.toLowerCase()
  mkdirSync(id, { recursive: true })
  writeFileSync(`${id}/index.html`, readFileSync('index.html', 'utf8').replaceAll('Gianmarco', nome).replaceAll('anteprima.jpg', `anteprima-${id}.jpg`).replaceAll('cartolina.jpg', `cartolina-${id}.jpg`)
    .replace('github.io/auguri/">', `github.io/auguri/${id}/">`).replace('<meta charset="utf-8">', '<meta charset="utf-8">\n<base href="../">'))
}
