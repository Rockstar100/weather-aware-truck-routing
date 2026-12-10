import { test, expect } from '@playwright/test';

test('Dallas to Chicago route search with real APIs', async ({ page }) => {
  await page.goto('/');
  
  // Fill in the form
  await page.locator('input#origin').fill('Dallas, TX');
  await page.locator('input#destination').fill('Chicago, IL');
  await page.locator('input#loadWeight').fill('35000');
  
  // Submit
  await page.locator('button[type="submit"]').click();
  
  // Wait for results (up to 30 seconds)
  await expect(page.locator('.route-card')).toHaveCount(3, { timeout: 30000 });
  
  // Check that map rendered
  await expect(page.locator('.leaflet-container')).toBeVisible();
  
  // Check for heatmap controls
  await expect(page.locator('.heatmap-controls')).toBeVisible();
  
  // Check no errors in console
  const errors: string[] = [];
  page.on('console', (msg) => {
    if (msg.type() === 'error') {
      errors.push(msg.text());
    }
  });
  
  await page.waitForTimeout(2000);
  
  // Should have no errors
  expect(errors.filter(e => !e.includes('DevTools'))).toHaveLength(0);
});
