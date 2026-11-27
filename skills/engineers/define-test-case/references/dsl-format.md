# DSL Format Reference

Read from `SKILL.md` before writing the first case (Workflow Step 4) and when naming DSL functions (Workflow Step 5).

## Test Case Structure

```javascript
// 1. Test Case Name Here
// Seam: <the public interface this case exercises, e.g. POST /api/checkout, CheckoutService.checkout()>
// Level: unit — <trigger>   ← only on a unit case; omit it and the case is integration

// setupFunction
// anotherSetupFunction
//
// actionThatTriggersLogic
//
// expectationFunction
// anotherExpectationFunction
```

### Structure Rules:
- **First line**: Test case name with number
- **Seam line**: The public interface under test — confirmed with the user before the case is written (see `SKILL.md`, Workflow Step 2)
- **Level line**: Present **only** on a unit case, naming the trigger that justifies it. Absent means integration, which is the default.
- **Setup phase**: Functions that arrange test state (no blank line between them)
- **Blank line**: Separates setup from action
- **Action phase**: Function(s) that trigger the behavior under test
- **Blank line**: Separates action from assertions
- **Assertion phase**: Functions that verify expected outcomes (no blank line between them)

## Naming Conventions

### Setup Functions (Arrange)
- Describe state being created: `userIsLoggedIn`, `cartHasThreeItems`, `databaseIsEmpty`
- Use present tense verbs: `createUser`, `seedDatabase`, `mockExternalAPI`
- **Mock only true external boundaries** — third-party APIs, payment/email providers, time, randomness. Never design a setup function that mocks an internal collaborator or module you own (e.g. `mockOrderValidator` is a red flag) — that bakes implementation-coupling into the case before any code exists.

### Action Functions (Act)
- Describe the event/action: `userClicksCheckout`, `orderIsSubmitted`, `apiReceivesRequest`
- Use active voice: `submitForm`, `sendRequest`, `processPayment`

### Assertion Functions (Assert)
- Start with `expect`: `expectOrderProcessed`, `expectUserRedirected`, `expectEmailSent`
- Be specific: `expectOrderInSage`, `expectCustomerBecamePartnerInExigo`
- Include negative cases: `expectNoEmailSent`, `expectOrderNotCreated`
