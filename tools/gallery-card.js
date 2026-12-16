// Save a map's share card headless: node tools/gallery-card.js MAP.html OUT.png [dark]
// Clicks Export > Share card in the map itself, so the card is the one a reader would save.
const {chromium} = require('playwright');
const {pathToFileURL} = require('url');

(async () => {
  const [map, out, theme] = process.argv.slice(2);
  const browser = await chromium.launch();
  const page = await browser.newPage({viewport: {width: 1280, height: 800}, acceptDownloads: true, colorScheme: theme === 'dark' ? 'dark' : 'light'});
  await page.goto(pathToFileURL(map).href);
  await page.locator('.xwrap > button').click();
  const [download] = await Promise.all([page.waitForEvent('download'), page.locator('.exportmenu button').last().click()]);
  await download.saveAs(out);
  await browser.close();
})().catch(error => { console.error(error.message); process.exit(1); });
