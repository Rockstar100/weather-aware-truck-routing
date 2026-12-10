import { test, expect } from '@playwright/test';

test.describe('Production verification', () => {
  test('Dallas to Chicago search with real APIs', async ({ page }) => {
    const consoleErrors: string[] = [];
    page.on('console', (msg) => {
      if (msg.type() === 'error' && !msg.text().includes('DevTools')) {
        consoleErrors.push(msg.text());
      }
    });

    await page.goto('/');
    
    // Fill form
    await page.locator('input#origin').fill('Dallas, TX');
    await page.locator('input#destination').fill('Chicago, IL');
    await page.locator('input#loadWeight').fill('35000');
    
    // Submit
    await page.locator('button[type="submit"]').click();
    
    // Wait for 3 route cards
    await expect(page.locator('.route-card')).toHaveCount(3, { timeout: 60000 });
    
    // Route cards carry the same colours as the map lines
    const cardSwatches = page.locator('.route-card .route-swatch');
    await expect(cardSwatches).toHaveCount(3);
    const cardColors = await cardSwatches.evaluateAll((nodes) =>
      nodes.map((node) => getComputedStyle(node).backgroundColor)
    );
    expect(cardColors).toEqual(['rgb(0, 123, 255)', 'rgb(40, 167, 69)', 'rgb(255, 107, 107)']);

    const legendSwatches = page.locator('.map-legend .route-swatch');
    await expect(legendSwatches).toHaveCount(3);
    const legendColors = await legendSwatches.evaluateAll((nodes) =>
      nodes.map((node) => getComputedStyle(node).backgroundColor)
    );
    expect(legendColors).toEqual(cardColors);

    // Check map rendered
    await expect(page.locator('.leaflet-container')).toBeVisible();
    
    // Check heatmap controls visible
    await expect(page.locator('.heatmap-controls')).toBeVisible();
    
    // Wait for heatmap to render
    await page.waitForTimeout(2000);
    
    // Check that heatmap canvas exists and has content
    const canvas = page.locator('canvas.leaflet-heatmap-layer');
    await expect(canvas).toBeVisible();
    
    // Check canvas has non-zero dimensions
    const canvasBox = await canvas.boundingBox();
    expect(canvasBox).not.toBeNull();
    expect(canvasBox!.width).toBeGreaterThan(0);
    expect(canvasBox!.height).toBeGreaterThan(0);
    
    // Click first route to show checkpoints
    await page.locator('.route-card').first().click();
    await page.waitForTimeout(500);
    
    // Click a checkpoint marker to show popup
    const marker = page.locator('.leaflet-marker-icon').first();
    if (await marker.isVisible()) {
      await marker.click();
      await page.waitForTimeout(300);
      
      // Check popup doesn't contain "Invalid Date"
      const popup = page.locator('.leaflet-popup-content');
      if (await popup.isVisible()) {
        const popupText = await popup.textContent();
        expect(popupText).not.toContain('Invalid Date');
      }
    }
    
    // Check no console errors
    expect(consoleErrors).toHaveLength(0);
    
    // Take screenshot  
    await page.screenshot({ path: 'test-results/dallas-chicago-search.png', fullPage: true });
  });
});
