import { test, expect } from '@playwright/test';

test.describe('Basic application tests', () => {
  let consoleErrors: string[] = [];

  test.beforeEach(async ({ page }) => {
    consoleErrors = [];
    page.on('console', (msg) => {
      if (msg.type() === 'error') {
        consoleErrors.push(msg.text());
      }
    });
  });

  test('application loads and displays route form', async ({ page }) => {
    await page.goto('/');
    
    await expect(page).toHaveTitle(/Weather-Aware Truck Routing/);
    await expect(page.locator('h1')).toContainText('Weather-Aware Truck Routing');
    
    // Form elements visible
    await expect(page.locator('input#origin')).toBeVisible();
    await expect(page.locator('input#destination')).toBeVisible();
    await expect(page.locator('input#loadWeight')).toBeVisible();
    await expect(page.locator('button[type="submit"]')).toContainText('Find Routes');
    
    // No console errors after load
    await page.waitForTimeout(500);
    expect(consoleErrors.filter(e => !e.includes('DevTools'))).toHaveLength(0);
  });

  test('mobile viewport map layout', async ({ page }) => {
    await page.setViewportSize({ width: 390, height: 844 });
    
    // Submit a quick search to get map rendered
    await page.goto('/');
    await page.locator('input#origin').fill('Dallas, TX');
    await page.locator('input#destination').fill('Houston, TX');
    await page.locator('button[type="submit"]').click();
    
    // Wait for results
    await expect(page.locator('.route-card')).toHaveCount(3, { timeout: 30000 });
    
    // Check map height on mobile
    const mapElement = page.locator('.route-map');
    await expect(mapElement).toBeVisible();
    
    const box = await mapElement.boundingBox();
    expect(box).not.toBeNull();
    expect(box!.height).toBeGreaterThan(200);
    
    // Take screenshot
    await page.screenshot({ path: '/opt/cursor/artifacts/mobile-map-390px.png', fullPage: true });
  });
});
