import { expect, test, type Page } from "@playwright/test";

const tokenKey = "sales-ai.access-token";
const app = (page: Page) => page.getByRole("navigation", { name: "Primary navigation" });
const serverError = (page: Page) => page.getByText("Can't reach the server");
const token = (page: Page) => page.evaluate((key) => sessionStorage.getItem(key), tokenKey);

/** Fake the two backend answers the login gate reads. Without this, the backend is down. */
async function fakeBackend(page: Page, { loginRequired = true, sessionStatus = 200 } = {}) {
  await page.route("**/api/core/api/health", (route) => route.fulfill({ json: { success: true, data: { status: "healthy", auth_required: loginRequired } } }));
  await page.route("**/api/core/api/auth/me", (route) => route.fulfill({ status: sessionStatus, json: { id: "1", email: "test@example.com", display_name: "Test Agent", role: "agent" } }));
}

const signIn = (page: Page) => page.addInitScript((key) => sessionStorage.setItem(key, "test-token"), tokenKey);

test("logged-out visitors get the login page and never see the app", async ({ page }) => {
  await fakeBackend(page);
  await page.addInitScript(() => {
    new MutationObserver(() => {
      if (document.querySelector("nav")) document.documentElement.dataset.sawApp = "yes";
    }).observe(document, { childList: true, subtree: true });
  });

  await page.goto("/dashboard");

  await expect(page).toHaveURL("/login");
  await expect(page.locator("html")).not.toHaveAttribute("data-saw-app");
});

test("the app stays closed while the backend is down", async ({ page }) => {
  await page.goto("/dashboard");
  await expect(serverError(page)).toBeVisible();
  await expect(app(page)).toBeHidden();

  await fakeBackend(page);
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(page).toHaveURL("/login");
});

test("a database outage doesn't sign people out", async ({ page }) => {
  await signIn(page);
  await fakeBackend(page, { sessionStatus: 500 });
  await page.goto("/dashboard");
  await expect(serverError(page)).toBeVisible();
  expect(await token(page)).toBe("test-token");

  await fakeBackend(page);
  await page.getByRole("button", { name: "Try again" }).click();
  await expect(app(page)).toBeVisible();
});

test("a rejected session goes to the login page", async ({ page }) => {
  await signIn(page);
  await fakeBackend(page, { sessionStatus: 401 });
  await page.goto("/dashboard");
  await expect(page).toHaveURL("/login");
  expect(await token(page)).toBeNull();
});

test("the app opens without a login when login is turned off", async ({ page }) => {
  await fakeBackend(page, { loginRequired: false });
  await page.goto("/dashboard");
  await expect(app(page)).toBeVisible();
});
