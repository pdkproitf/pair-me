# Worked Example

Read from `SKILL.md` before writing the first case (Workflow Step 4), to see a full phase of cases at one outer seam.

One outer seam — `POST /api/checkout` — carries every integration case for the phase.

```javascript
// 1. User can checkout with a valid cart
// Seam: POST /api/checkout

// userIsLoggedIn
// cartHasItems([{ price: 10 }, { price: 5 }])
// regionTaxRateIs('DE', 0.19)
//
// userSubmitsCheckout()
//
// expectOrderConfirmed()
// expectOrderTotalEquals(17.85)

// 2. Checkout fails when payment is declined
// Seam: POST /api/checkout

// userIsLoggedIn
// cartHasItems([{ price: 20 }])
// paymentWillBeDeclined()
//
// userSubmitsCheckout()
//
// expectCheckoutFailed()
// expectOrderNotCreated()

// 3. Checkout is blocked for unauthenticated users
// Seam: POST /api/checkout

// userIsLoggedOut
// cartHasItems([{ price: 10 }])
//
// userSubmitsCheckout()
//
// expectResponseStatus(401)
// expectOrderNotCreated()

// 4. Tax is 0 for a zero-rated region with a business buyer
// Seam: calculateTax()
// Level: unit — combinatorics; 14 region × buyer-type combinations, case 1 covers the wiring

// buyerIsBusinessIn('EU-ZERO-RATED')
//
// calculateTax({ subtotal: 100 })
//
// expectTaxEquals(0)
```

Split: 3 integration, 1 unit. Case 1 proves the route wires tax into the order total (15 + 19% = 17.85), so the remaining 13 region/buyer combinations do not need 13 slow route cases — they belong at `calculateTax()`, and case 4 is the first of them.

Note case 1: the expectation asserts a concrete literal (`17.85`), not a recomputation of subtotal × rate — see `anti-patterns.md`.

## One Case, One Behavior — BAD and GOOD

The examples for the **One Case, One Behavior** rule in `SKILL.md`.

```javascript
// BAD — one case asserting two unrelated behaviors
// 1. User can checkout with a valid cart

// userIsLoggedIn
// cartHasItems([{ price: 10 }])
//
// userSubmitsCheckout()
//
// expectOrderConfirmed()
// expectConfirmationEmailSent()   // a second behavior smuggled into case 1
```

```javascript
// GOOD — split into two cases, each independently implementable
// 1. User can checkout with a valid cart

// userIsLoggedIn
// cartHasItems([{ price: 10 }])
//
// userSubmitsCheckout()
//
// expectOrderConfirmed()

// 2. Checkout sends a confirmation email

// userIsLoggedIn
// cartHasItems([{ price: 10 }])
//
// userSubmitsCheckout()
//
// expectConfirmationEmailSent()
```
