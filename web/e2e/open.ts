/** The built page and a browser to look at it. DIST: another folder than `dist`. PORT: another port. CHROMIUM: another browser. */
import { fileURLToPath } from 'node:url'
import { type Browser, chromium } from 'playwright-core'
import { preview } from 'vite'

const root = fileURLToPath(new URL('..', import.meta.url))

export async function open(port: number): Promise<{ home: string; browser: Browser; close(): Promise<void> }> {
  const at = Number(process.env.PORT ?? port)
  const server = await preview({ root, preview: { port: at, strictPort: true }, ...(process.env.DIST && { build: { outDir: process.env.DIST } }) })
  const browser = await chromium.launch({ executablePath: process.env.CHROMIUM, args: ['--disable-gpu'] })
  return {
    home: `http://localhost:${at}/`,
    browser,
    async close() {
      await browser.close()
      await server.close()
    },
  }
}
