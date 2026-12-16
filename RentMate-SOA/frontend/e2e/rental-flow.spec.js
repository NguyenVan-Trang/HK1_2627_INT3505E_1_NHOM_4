import { expect, test } from "@playwright/test";

const OWNER = { email: "owner1@rentmate.invalid", password: "RentMate-Demo-2026!" };

async function login(page, { email, password }) {
  await page.goto("/login");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Mật khẩu").fill(password);
  await page.getByRole("button", { name: "Đăng nhập" }).click();
  await expect(page.locator(".avatar")).toBeVisible();
}

async function logout(page) {
  await page.getByRole("button", { name: "Đăng xuất" }).click();
  await expect(page.getByRole("link", { name: "Đăng nhập" }).first()).toBeVisible();
}

async function registerRenter(page, label) {
  const email = `thue${label}${Date.now()}@test.com`;
  await page.goto("/register");
  await page.getByLabel("Họ và tên").fill("Nguoi Thue E2E");
  await page.getByLabel("Email").fill(email);
  await page.getByLabel("Mật khẩu").fill("password123");
  await page.getByRole("button", { name: "Tạo tài khoản" }).click();
  await expect(page.locator(".avatar")).toBeVisible();
  return { email, password: "password123" };
}

// Gửi yêu cầu thuê món đầu tiên (của owner1) với số ngày cho trước, bắt đầu từ ngày bắt đầu đã chọn.
async function requestFirstItem(page, preset) {
  await page.goto("/");
  await page.locator(".tag-card").first().click();
  await expect(page.locator(".cal")).toBeVisible();
  const itemPath = new URL(page.url()).pathname;
  await page.getByRole("button", { name: preset }).click();
  await page.getByRole("button", { name: "Gửi yêu cầu thuê" }).click();
  await expect(page).toHaveURL(/\/requests$/);
  return itemPath;
}

async function ownerApproveLatest(page) {
  await login(page, OWNER);
  await expect(page.locator(".nav .badge")).toBeVisible();
  await page.goto("/requests");
  await page.getByRole("button", { name: "Duyệt", exact: true }).first().click();
  await expect(page.locator(".alert-ok")).toContainText("Đã duyệt");
  await page.getByRole("tab", { name: "Giao dịch thuê" }).click();
  await expect(page.locator(".list > li").first()).toContainText("Đã xác nhận");
}

test.beforeEach(({ page }) => {
  page.on("dialog", (dialog) => dialog.accept());
});

test("toàn bộ vòng đời: gửi, duyệt, bàn giao, hoàn tất, đánh giá", async ({ page }) => {
  const renter = await registerRenter(page, "a");
  await requestFirstItem(page, "3 ngày");
  await expect(page.locator(".list > li").first()).toContainText("Chờ duyệt");
  await logout(page);

  await ownerApproveLatest(page);
  const row = page.locator(".list > li").first();
  await row.getByRole("button", { name: "Bàn giao đồ" }).click();
  await expect(row).toContainText("Đang thuê");
  await row.getByRole("button", { name: "Hoàn tất giao dịch" }).click();
  await expect(row).toContainText("Hoàn tất");
  await logout(page);

  await login(page, renter);
  await page.goto("/requests");
  await page.getByRole("tab", { name: "Giao dịch thuê" }).click();
  await page.getByRole("button", { name: "Đánh giá món đồ" }).first().click();
  await page.getByRole("button", { name: "5 sao" }).click();
  await page.getByRole("button", { name: "Gửi đánh giá" }).click();
  await expect(page.locator(".alert-ok")).toContainText("Cảm ơn");
});

test("người thuê hủy giao dịch và lịch hiện ngày đã kín", async ({ page }) => {
  const renter = await registerRenter(page, "b");
  const itemPath = await requestFirstItem(page, "1 ngày");
  await logout(page);
  await ownerApproveLatest(page);
  await logout(page);

  await login(page, renter);
  await page.goto(itemPath);
  await expect(page.locator(".cal-day.booked").first()).toBeVisible();

  await page.goto("/requests");
  await page.getByRole("tab", { name: "Giao dịch thuê" }).click();
  const row = page.locator(".list > li").first();
  await row.getByRole("button", { name: "Hủy giao dịch" }).click();
  await expect(row).toContainText("Đã hủy");

  await page.goto(itemPath);
  await expect(page.locator(".cal")).toBeVisible();
  await expect(page.locator(".cal-day.booked")).toHaveCount(0);
});

test("yêu thích một món đồ và xem trong trang Yêu thích", async ({ page }) => {
  await page.goto("/");
  const first = page.locator(".tag-card").first();
  const name = await first.locator("h3").innerText();
  await first.locator(".heart").click();
  await page.getByRole("link", { name: "Yêu thích", exact: true }).click();
  await expect(page.locator(".tag-card h3", { hasText: name })).toBeVisible();
});

test("hồ sơ chủ đồ hiện đồ đang cho thuê", async ({ page }) => {
  await page.goto("/");
  await page.locator(".tag-card").first().click();
  await page.getByRole("link", { name: "Xem hồ sơ" }).click();
  await expect(page.getByRole("heading", { name: "Đang cho thuê" })).toBeVisible();
  await expect(page.locator(".tag-card").first()).toBeVisible();
});
