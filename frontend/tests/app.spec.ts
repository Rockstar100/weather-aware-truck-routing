import { test, expect } from '@playwright/test';

test('application loads and displays route form', async ({ page }) => {
  await page.goto('/');
  
  await expect(page).toHaveTitle(/Weather-Aware Truck Routing/);
  
  await expect(page.locator('h1')).toContainText('Weather-Aware Truck Routing');
  
  await expect(page.locator('input#origin')).toBeVisible();
  await expect(page.locator('input#destination')).toBeVisible();
  await expect(page.locator('input#loadWeight')).toBeVisible();
  
  await expect(page.locator('button[type="submit"]')).toContainText('Find Routes');
});

test('no console errors on initial load', async ({ page }) => {
  const errors: string[] = [];
  page.on('console', (msg) => {
    if (msg.type() === 'error') {
      errors.push(msg.text());
    }
  });
  
  await page.goto('/');
  await page.waitForTimeout(1000);
  
  expect(errors).toHaveLength(0);
});
