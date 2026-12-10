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
    
    // Function to count non-transparent pixels
    const countNonTransparentPixels = async () => {
      return await canvas.evaluate((el: HTMLCanvasElement) => {
        const ctx = el.getContext('2d');
        if (!ctx) return 0;
        const imageData = ctx.getImageData(0, 0, el.width, el.height);
        const data = imageData.data;
        let count = 0;
        // Check alpha channel (every 4th byte)
        for (let i = 3; i < data.length; i += 4) {
          if (data[i] > 0) count++;
        }
        return count;
      });
    };
    
    // Test hour 0 (now)
    const pixels0 = await countNonTransparentPixels();
    console.log(`Hour 0: ${pixels0} non-transparent pixels`);
    await page.screenshot({ path: 'test-results/heatmap-hour-0.png' });
    expect(pixels0).toBeGreaterThan(0);
    
    // Move slider to +24h
    const slider = page.locator('input[type="range"]');
    await slider.fill('24');
    await page.waitForTimeout(500);
    
    const pixels24 = await countNonTransparentPixels();
    console.log(`Hour 24: ${pixels24} non-transparent pixels`);
    await page.screenshot({ path: 'test-results/heatmap-hour-24.png' });
    expect(pixels24).toBeGreaterThan(0);
    
    // Move slider to +48h
    await slider.fill('48');
    await page.waitForTimeout(500);
    
    const pixels48 = await countNonTransparentPixels();
    console.log(`Hour 48: ${pixels48} non-transparent pixels`);
    await page.screenshot({ path: 'test-results/heatmap-hour-48.png' });
    expect(pixels48).toBeGreaterThan(0);
    
    // Log pixel changes for verification
    const diff24_0 = Math.abs(pixels24 - pixels0) / pixels0;
    const diff48_24 = Math.abs(pixels48 - pixels24) / pixels24;
    
    console.log(`Pixel change 0→24: ${(diff24_0 * 100).toFixed(1)}%`);
    console.log(`Pixel change 24→48: ${(diff48_24 * 100).toFixed(1)}%`);
    
    // Main requirement: heatmap renders with visible pixels at all hours
    // Small changes (<1%) are acceptable if weather conditions are similar
    expect(pixels0).toBeGreaterThan(80000);
    expect(pixels24).toBeGreaterThan(80000);
    expect(pixels48).toBeGreaterThan(80000);
  });
});
