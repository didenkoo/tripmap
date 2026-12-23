const {test, expect} = require('@playwright/test');
const base = 'http://127.0.0.1:8765/';
const maps = [
  {guide: 'bali-guide', app: 'BaliGuideApp', lat: -8.5069, lng: 115.2625},
  {guide: 'rome-guide', app: 'RomeGuideApp', lat: 41.9028, lng: 12.4964},
  {guide: 'novgorod-guide', app: 'NovgorodGuideApp', lat: 58.5216, lng: 31.2757},
  {guide: 'vitebsk-guide', app: 'VitebskGuideApp', lat: 55.1904, lng: 30.2049},
  {guide: 'pskov-guide', app: 'PskovGuideApp', lat: 57.8194, lng: 28.3318},
  {guide: 'moscow-guide', app: 'MoscowGuideApp', lat: 55.7536, lng: 37.6215},
];

async function openMap(browser, map, options = {}) {
  const context = await browser.newContext({
    viewport: {width: 1280, height: 800},
    reducedMotion: 'reduce',
    permissions: ['geolocation'],
    geolocation: {latitude: map.lat, longitude: map.lng, accuracy: 25},
    ...options,
  });
  const page = await context.newPage();
  const errors = [];
  page.on('pageerror', error => errors.push(error.message));
  await page.route('https://tile.openstreetmap.org/**', route => route.abort());
  const response = await page.goto(base + map.guide + '/');
  expect(response.ok()).toBeTruthy();
  await expect(page.locator('#map.leaflet-container')).toBeVisible();
  return {context, page, errors};
}

for (const map of maps) {
  test('Я здесь: ' + map.guide, async ({browser}) => {
    const {context, page, errors} = await openMap(browser, map);
    try {
      await expect(page.locator('#locate-button')).toBeVisible();
      await expect(page.locator('#locate-button')).toContainText('Я здесь');
      await expect(page.locator('#location-status')).toBeHidden();

      await page.locator('#locate-button').click();
      await expect(page.locator('.user-location-marker__dot')).toBeVisible();
      await expect(page.locator('#location-status')).toContainText('Вы здесь. Точность: ±25 м.');
      await expect(page.locator('#locate-button')).toHaveAttribute('aria-busy', 'false');
      await expect(page.locator('#locate-button')).toHaveClass(/is-active/);

      const state = await page.evaluate(app => {
        const instance = window[app];
        const center = instance.map.getCenter();
        const position = instance.locate.getPosition();
        let accuracyRadius = null;
        instance.map.eachLayer(layer => {
          if (layer instanceof L.Circle && layer.options.fillColor === '#3b82f6') accuracyRadius = layer.getRadius();
        });
        return {lat: center.lat, lng: center.lng, zoom: instance.map.getZoom(),
          positionLat: position.lat, accuracyRadius};
      }, map.app);
      expect(state.lat).toBeCloseTo(map.lat, 3);
      expect(state.lng).toBeCloseTo(map.lng, 3);
      expect(state.positionLat).toBeCloseTo(map.lat, 5);
      expect(state.zoom).toBeGreaterThanOrEqual(16);
      expect(state.accuracyRadius).toBe(25);
      expect(errors).toEqual([]);
    } finally {
      await context.close();
    }
  });
}

test('Я здесь: отказ в доступе и понятная ошибка', async ({browser}) => {
  const map = maps.find(item => item.guide === 'pskov-guide');
  const {context, page, errors} = await openMap(browser, map);
  try {
    await page.evaluate(() => {
      navigator.geolocation.getCurrentPosition = (success, error) => error({code: 1});
    });
    await page.locator('#locate-button').click();
    await expect(page.locator('#location-status')).toContainText('Доступ к геолокации запрещён');
    await expect(page.locator('#location-status')).toHaveClass(/is-error/);
    await expect(page.locator('#locate-button')).toBeEnabled();
    await expect(page.locator('#locate-button')).toContainText('Я здесь');
    await expect(page.locator('.user-location-marker').first()).toHaveCount(0);
    expect(errors).toEqual([]);
  } finally {
    await context.close();
  }
});

test('Я здесь: ожидание ответа и восстановление кнопки', async ({browser}) => {
  const map = maps.find(item => item.guide === 'pskov-guide');
  const {context, page, errors} = await openMap(browser, map);
  try {
    await page.evaluate(() => {
      navigator.geolocation.getCurrentPosition = (success, error) => {
        window.__finishGeo = () => error({code: 3});
      };
    });
    await page.locator('#locate-button').click();
    await expect(page.locator('#locate-button')).toBeDisabled();
    await expect(page.locator('#locate-button')).toHaveAttribute('aria-busy', 'true');
    await expect(page.locator('#locate-button')).toContainText('Ищу…');
    await expect(page.locator('#location-status')).toContainText('Определяем ваше местоположение');
    await page.evaluate(() => window.__finishGeo());
    await expect(page.locator('#location-status')).toContainText('истекло время ожидания');
    await expect(page.locator('#locate-button')).toBeEnabled();
    await expect(page.locator('#locate-button')).toContainText('Я здесь');
    expect(errors).toEqual([]);
  } finally {
    await context.close();
  }
});

for (const width of [400, 360, 320]) {
  test('Я здесь: узкий экран ' + width + 'px', async ({browser}) => {
    const map = maps.find(item => item.guide === 'pskov-guide');
    const {context, page, errors} = await openMap(browser, map, {viewport: {width, height: 780}});
    try {
      await expect(page.locator('.map-tool--locate .map-tool__label')).toHaveCSS('position', 'absolute');
      const boxes = await page.evaluate(() => {
        const box = selector => {
          const rect = document.querySelector(selector).getBoundingClientRect();
          return {left: rect.left, right: rect.right, top: rect.top, bottom: rect.bottom};
        };
        const overlaps = (a, b) => !(a.right <= b.left || a.left >= b.right || a.bottom <= b.top || a.top >= b.bottom);
        return {brandTools: overlaps(box('.map-brand'), box('.map-tools')),
          scrollWidth: document.documentElement.scrollWidth, innerWidth};
      });
      expect(boxes.brandTools).toBe(false);
      expect(boxes.scrollWidth).toBeLessThanOrEqual(boxes.innerWidth);

      await page.locator('#locate-button').click();
      await expect(page.locator('.user-location-marker__dot')).toBeVisible();
      await expect(page.locator('#location-status')).toBeVisible();
      const statusCaption = await page.evaluate(() => {
        const a = document.querySelector('#location-status').getBoundingClientRect();
        const b = document.querySelector('.map-caption').getBoundingClientRect();
        return !(a.right <= b.left || a.left >= b.right || a.bottom <= b.top || a.top >= b.bottom);
      });
      expect(statusCaption).toBe(false);
      expect(errors).toEqual([]);
    } finally {
      await context.close();
    }
  });
}
