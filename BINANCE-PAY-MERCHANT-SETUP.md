# Matrix Glory — Binance Pay Merchant API Setup

This website supports two credit-purchase paths:

- **Manual Binance ID (BUID):** the user pays the configured Binance ID and submits an order/reference ID. An owner reviews the request and approves or rejects it.
- **Binance Pay Merchant API:** the website creates a Binance-hosted checkout order. The user pays in Binance Pay and presses **Verify Payment**. The server queries Binance and checks the exact merchant order number, USDT currency and amount before it can add credits.

A normal personal Binance Pay account/BUID is **not** the same as a Binance Pay Merchant API account. Merchant API credentials are issued through Binance merchant onboarding. Availability and approval depend on Binance's current eligibility and review process; do not assume a personal account or every country is eligible.

Official references:

- Binance Pay merchant API onboarding and credentials: <https://developers.binance.com/en/docs/products/binance-pay-merchant/authentication>
- API authentication/signature rules: <https://developers.binance.com/en/docs/products/binance-pay-merchant/api-common>
- Create Order V3: <https://developers.binance.com/en/docs/products/binance-pay-merchant/api-order-create-v3>
- Query Order: <https://developers.binance.com/en/docs/products/binance-pay-merchant/api-order-query>

## 1. Apply for merchant access

1. Open Binance's official merchant information/support channel: <https://merchant.binance.com/>.
2. Sign in with the Binance account used for the business/merchant application.
3. Apply for Binance Pay Merchant access and complete the onboarding/document checks Binance requests. Binance may require business details and identity/business verification (KYC/KYB) before the Merchant Admin Portal or API credentials are enabled.
4. Wait for Binance to approve the merchant account. If the merchant dashboard does not show API management, contact Binance Merchant Support; a normal consumer Binance Pay account does not automatically include Merchant API access.
5. Confirm from Binance that USDT merchant acquiring is available for your merchant account and the order limits/currencies that apply.

Do not use a personal peer-to-peer transfer receipt as proof of a Merchant API order. The API integration only trusts the order Binance created under this merchant account.

## 2. Create API credentials

After merchant approval:

1. Sign in to the Binance Merchant Admin Portal.
2. Open API management / API key management (the label may differ by portal version).
3. Create an **API Identity Key** and its matching **API Secret Key**.
4. Copy both values when shown. The Secret Key is private. Never put it in GitHub, browser JavaScript, source files, screenshots, chat, or a public issue.
5. If Binance provides an API IP allowlist/security setting, follow the Merchant Portal instructions. Railway egress IPs may not be a single fixed address on every plan; do not guess an IP. If Binance reports code `400004` (invalid API key or IP), verify the Identity Key and the allowlist against the actual outbound IP configuration available for your Railway plan.

The website signs each HTTPS JSON request on the backend using Binance's documented HMAC-SHA512 scheme. It never sends the Secret Key to a visitor's browser.

## 3. Configure the website from Admin Panel

No Binance API token needs to be added to GitHub. For this integration, enter Merchant credentials in the website's owner-only settings:

1. Sign in to the **Admin Panel**.
2. Open **Payments & Revenue**.
3. Find **Payment Gateway & Credit Purchase**.
4. Set **Payment Provider** to `Binance Pay Merchant API`.
5. Set **Verification Mode**:
   - `Manual Admin Approval`: the user pays and presses Verify Payment; the server confirms PAID, exact order reference, USDT and amount; then the request appears in Credit Purchase Approvals. Admin chooses Approve & Credit or Reject.
   - `Automatic Binance Verification`: the user pays and presses Verify Payment; after Binance confirms the exact order as PAID with the expected USDT amount, the server credits the account once and sends an admin notification. Unpaid/canceled/expired/refunded orders never add credits.
6. Set **Price per Credit (USDT)**. For example, if the price is `1.00`, 10 credits cost `10.00 USDT`. This price is read when an order is created; existing orders keep their recorded amount and verification mode.
7. Paste the **API Identity Key / Certificate SN** into the identity field.
8. Paste the matching **API Secret Key** into the secret field.
9. Click **Save Payment Settings**. The settings are encrypted on the server and saved under the persistent `/data` volume. The API keys are not returned to the browser after save; leaving the key fields blank preserves the existing saved keys.
10. Click **Test Binance API**. A successful test queries a deliberately non-existent test order. Binance's documented `400202 ORDER_NOT_FOUND` response is expected and proves the signed query reached the merchant API; invalid signature/key/IP errors are not success.

Use the `Test Binance API` action before enabling checkout. If you have not received Merchant API credentials from Binance, keep `Manual Binance ID (BUID)` selected until merchant approval is complete.

## 4. What the user sees

1. The user signs in and opens Buy Credits.
2. The user chooses a credit amount and presses **Create & Open Binance Pay Checkout**.
3. The backend creates a unique 32-character merchant reference and asks Binance for a hosted checkout URL.
4. The user is redirected to the Binance-hosted checkout and confirms the payment in Binance.
5. The user returns to the website and presses **Verify Payment** on that transaction.
6. The website queries Binance using its own saved merchant reference. It does not trust a user-entered status, screenshot, transaction text, or client-supplied amount.

The user cannot submit another person's payment record: order lookup is bound to the signed-in username and the internal payment ID.

## 5. How verification and crediting work

The server only credits a Binance API order when all of these conditions are true:

- Binance Query Order returns `PAID`.
- Binance's `merchantTradeNo` exactly matches the order created by this website.
- Binance's actual amount exactly matches the stored order amount (two decimal places for this credit price configuration).
- Binance reports the currency as `USDT`.
- The internal payment has not already been settled.

Credit settlement is performed in a SQLite write transaction with a unique settlement record. Repeated clicks or simultaneous verification attempts cannot add the same payment twice.

Statuses:

- `PENDING` / `INITIAL`: no credits. The user may pay and check again.
- `PAID` with the exact reference, amount and currency: automatic mode credits once; manual mode moves to `Paid · Awaiting admin`.
- `CANCELED`, `ERROR`, `EXPIRED`: no credits; the request is marked canceled/expired.
- `REFUNDING` / `REFUNDED`: no credits are added by this verifier.
- `PAID` with a mismatched amount/currency/reference: `Needs review`. No credits are added and the admin is alerted. The admin approval button is intentionally unavailable for this mismatch, because a received-but-wrong payment needs a separate investigation/refund decision.

**Refunds are not initiated automatically by this integration.** If Binance captured funds but the order is wrong, canceled by an admin, or needs a refund, process the refund through the Binance Merchant Portal and reconcile the payment there. The site never claims it has issued a refund when it has not.

## 6. Admin notifications

When Automatic mode is selected, the admin receives an in-app/push alert after an automatic approval, a canceled/expired/refunded status transition, or a paid order that needs review. The notification is generated when the user presses Verify Payment and the server receives the Binance result; this package does not run a background polling worker for every open order.

In Manual mode, an exact Binance PAID result is sent to the admin approval queue. The admin must approve or reject it.

## 7. Persistent storage and backups

The following files are stored under Railway's persistent `/data` volume:

- `binance_pay_settings.enc` — encrypted merchant settings.
- `binance_pay_config.key` — encryption key needed to decrypt those settings.
- The application's SQLite database and JSON compatibility mirrors.

Keep the Railway volume mounted at `/data` and preserve the **entire volume** when redeploying, backing up, migrating, or restoring. The encrypted settings file and its encryption key must stay together. Never commit `/data`, database files, `.env` files or either Binance credential to GitHub.

If the encryption key is lost, the old encrypted merchant settings cannot be recovered; enter newly issued API credentials in Admin Panel after restore.

## 8. Troubleshooting

- **Invalid signature / code `400002`:** check that the Identity Key and Secret Key are the matching pair. Server signs the exact compact JSON body with HMAC-SHA512.
- **Invalid timestamp / code `400003`:** check Railway host time synchronization. Binance requires request timestamps to be current.
- **Invalid API key or IP / code `400004`:** check the API Identity Key and Binance Merchant Portal IP allowlist. Do not guess a Railway IP; confirm the actual outbound IP/plan capability.
- **Order not found / code `400202`:** for the API test this is expected for the deliberately random test order. For a real user transaction, check that the order was created using this merchant account and that the stored merchant reference is unchanged.
- **Checkout URL missing:** inspect Merchant Portal account status, supported terminal type, currency and Binance's Create Order response/error.
- **No credits after the user paid:** use the user's transaction card to Verify Payment. Check the exact merchant trade number, status, amount and currency in Admin Panel → Payments & Revenue. No credits are issued while Binance is still pending or any field mismatches.

## 9. Manual BUID fallback

If Binance does not approve Merchant API access, select `Manual Binance ID (BUID)` and keep `Manual Admin Approval`. This is the old workflow: users pay the configured BUID, submit the Binance order/reference ID, and the admin reviews the request. The Merchant API credentials are not required for this mode.
