# 🔌 Identity Domain Public API

> *"Define the official business operations exposed by the Identity Domain to the rest of AstroLearn AI."*

> [!NOTE]
>
> ## 📌 Domain Information
>
> | Property | Value |
> |----------|-------|
> | 🏛️ Domain | Identity |
> | 📄 Document | Public API |
> | 👥 Owner | Identity Team |
> | 🟢 Status | Design Phase |
> | 🏗️ Architecture | Domain-Driven Design (DDD) |

---

# 🛡️ Purpose

This document defines the **public contract** of the Identity Domain.

The Public API specifies the business operations that other domains and the application layer may invoke.

It deliberately hides:

- Internal business rules
- Aggregate implementation
- Persistence
- Infrastructure
- Framework details

> ⭐ **Key Principle**
>
> Consumers interact with the Identity Domain through its public capabilities—not through its internal implementation.

---

# 🎯 Design Goals

The Public API is designed to:

- ✅ Expose business capabilities
- ✅ Preserve encapsulation
- ✅ Prevent implementation leakage
- ✅ Maintain stable domain contracts
- ✅ Enable future internal refactoring without affecting consumers

---

# 🗺️ Public API Overview

```text
                    Identity Domain

                +----------------------+
                |   Public Operations  |
                +----------------------+

    Register Identity
    Verify Identity
    Authenticate Identity
    Change Password
    Reset Password
    Assign Role
    Revoke Role
    Suspend Identity
    Activate Identity
    Deactivate Identity
    Find Identity
```

---

# 📋 Public Operations

## ⚡ Register Identity

### Purpose

Create a new trusted identity.

### Input

- Email
- Password
- Actor Type

### Output

- Identity

### Published Events

- IdentityRegistered

---

## ⚡ Verify Identity

### Purpose

Verify ownership of an identity.

### Input

- Verification Token

### Output

- Verified Identity

### Published Events

- IdentityVerified
- IdentityActivated

---

## ⚡ Authenticate Identity

### Purpose

Authenticate an existing identity.

### Input

- Email
- Password

### Output

- Authenticated Identity

---

## ⚡ Find Identity

### Purpose

Retrieve trusted identity information.

### Input

- IdentityId

### Output

- Identity

---

## ⚡ Change Password

### Purpose

Update identity credentials.

### Input

- IdentityId
- Current Password
- New Password

### Output

- Updated Identity

### Published Events

- PasswordChanged

---

## ⚡ Reset Password

### Purpose

Recover identity credentials.

### Input

- Reset Token
- New Password

### Output

- Updated Identity

### Published Events

- PasswordReset

---

## ⚡ Assign Role

### Purpose

Assign a business role.

### Input

- IdentityId
- Role

### Output

- Updated Identity

### Published Events

- RoleAssigned

---

## ⚡ Revoke Role

### Purpose

Remove a business role.

### Published Events

- RoleRevoked

---

## ⚡ Suspend Identity

### Purpose

Temporarily suspend an identity.

### Published Events

- IdentitySuspended

---

## ⚡ Activate Identity

### Purpose

Activate an identity.

### Published Events

- IdentityActivated

---

## ⚡ Deactivate Identity

### Purpose

Deactivate an identity.

### Published Events

- IdentityDeactivated

---

# 🔒 Internal Operations (Not Public)

The following operations remain internal to the Identity Domain.

| ❌ Internal Operation | Reason |
|----------------------|--------|
| Password Hashing | Implementation detail |
| Password Validation Rules | Internal business logic |
| Aggregate Persistence | Infrastructure concern |
| Domain Event Publishing | Internal mechanism |
| Role Validation | Aggregate responsibility |
| Permission Resolution | Internal authorization logic |

These operations must never be called directly by external domains.

---

# 🤝 Consumers of the Public API

The following components are expected to use the Identity Domain.

| Consumer | Purpose |
|----------|---------|
| Application Layer | Execute business workflows |
| Knowledge Domain | Validate identity before granting access |
| Learning Domain | Associate progress with identities |
| Assessment Domain | Associate attempts with identities |
| Analytics Domain | Retrieve identity information |
| Integration Domain | Authenticate external services |

---

# 📜 Public API Rules

The Identity Domain guarantees the following:

- Every returned Identity is valid.
- Authentication is consistently enforced.
- Authorization decisions follow business rules.
- Internal implementation details remain hidden.
- Domain invariants are preserved.

Consumers must never bypass the Public API.

---

# 🚧 What the Public API Does Not Expose

The Public API intentionally hides:

- Database tables
- SQL queries
- JWT generation
- Password hashing
- Event bus implementation
- ORM models
- Framework classes

These remain implementation details.

---

# 🌱 Future Public Operations

Future versions may expose:

- Register Service Account
- Authenticate API Key
- Register MFA Device
- Verify MFA Code
- Start SSO Login
- Complete OAuth Login

These extensions preserve the existing public contract.

---

# 📖 Summary

The Identity Domain Public API defines the official business capabilities available to the rest of AstroLearn AI.

It acts as the stable contract between the Identity Domain and its consumers, ensuring that business logic remains encapsulated while allowing other domains to interact through well-defined operations.

---

> ⭐ **Remember**
>
> **A well-designed Public API exposes business capabilities—not implementation details.**