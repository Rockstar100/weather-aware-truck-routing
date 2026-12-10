import { test, expect } from '@playwright/test';

test.describe('Heatmap pixel verification', () => {
  test('Dallas heatmap has visible pixels across slider hours', async ({ page }) => {
    await page.goto('/');
    
    // Start timing
    const startTime = Date.now();
    
    // Fill form for Dallas → Chicago
    await page.locator('input#origin').fill('Dallas, TX');
    await page.locator('input#destination').fill('Chicago, IL');
    await page.locator('input#loadWeight').fill('35000');
    
    // Submit
    await page.locator('button[type="submit"]').click();
    
    // Wait for results
    await expect(page.locator('.route-card')).toHaveCount(3, { timeout: 60000 });
    
    const searchTime = Date.now() - startTime;
    console.log(`Search completed in ${searchTime}ms`);
    
    // Wait for heatmap to render
    await page.waitForTimeout(2000);
    
    // Check canvas exists
    const canvas = page.locator('canvas.leaflet-heatmap-layer');
    await expect(canvas).toBeVisible();
    
    const sampleHeat = async () => {
      return await canvas.evaluate((el: HTMLCanvasElement) => {
        const ctx = el.getContext('2d');
        if (!ctx) return { count: 0, meanR: 0, meanG: 0, meanB: 0 };
        const imageData = ctx.getImageData(0, 0, el.width, el.height);
        const data = imageData.data;
        let count = 0;
        let r = 0;
        let g = 0;
        let b = 0;
        for (let i = 0; i < data.length; i += 4) {
          if (data[i + 3] > 20) {
            count += 1;
            r += data[i];
            g += data[i + 1];
            b += data[i + 2];
          }
        }
        return {
          count,
          meanR: count ? r / count : 0,
          meanG: count ? g / count : 0,
          meanB: count ? b / count : 0,
        };
      });
    };

    const slider = page.locator('input[type="range"]');

    const hour0 = await sampleHeat();
    console.log(`Hour 0: ${hour0.count} px rgb(${hour0.meanR.toFixed(1)}, ${hour0.meanG.toFixed(1)}, ${hour0.meanB.toFixed(1)})`);
    await page.screenshot({ path: 'test-results/heatmap-hour-0.png' });
    expect(hour0.count).toBeGreaterThan(1000);

    await slider.fill('24');
    await page.waitForTimeout(600);
    const hour24 = await sampleHeat();
    console.log(`Hour 24: ${hour24.count} px rgb(${hour24.meanR.toFixed(1)}, ${hour24.meanG.toFixed(1)}, ${hour24.meanB.toFixed(1)})`);
    await page.screenshot({ path: 'test-results/heatmap-hour-24.png' });
    expect(hour24.count).toBeGreaterThan(1000);

    await slider.fill('48');
    await page.waitForTimeout(600);
    const hour48 = await sampleHeat();
    console.log(`Hour 48: ${hour48.count} px rgb(${hour48.meanR.toFixed(1)}, ${hour48.meanG.toFixed(1)}, ${hour48.meanB.toFixed(1)})`);
    await page.screenshot({ path: 'test-results/heatmap-hour-48.png' });
    expect(hour48.count).toBeGreaterThan(1000);

    const colorDistance = (a: { meanR: number; meanG: number; meanB: number }, b: typeof a) =>
      Math.hypot(a.meanR - b.meanR, a.meanG - b.meanG, a.meanB - b.meanB);
    const shift = Math.max(colorDistance(hour0, hour24), colorDistance(hour24, hour48), colorDistance(hour0, hour48));
    console.log(`Max color shift: ${shift.toFixed(1)}`);
    expect(shift).toBeGreaterThan(8);
  });
});
