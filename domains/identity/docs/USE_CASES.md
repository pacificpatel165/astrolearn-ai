# ⚡ Identity Domain Use Cases

> *"Define the business capabilities that establish, verify, and manage trusted identities within AstroLearn AI."*

> [!NOTE]
>
> ## 📌 Domain Information
>
> | Property | Value |
> |----------|-------|
> | 🏛️ Domain | Identity |
> | 📄 Document | Use Cases |
> | 👥 Owner | Identity Team |
> | 🟢 Status | Design Phase |
> | 🏗️ Architecture | Domain-Driven Design (DDD) |

---

# 🛡️ Purpose

This document defines the business use cases owned by the Identity Domain.

A **use case** represents a complete business capability that delivers value to an actor.

It answers the question:

> **"What business operations can this domain perform?"**

---

# 🎯 Design Principles

The Identity Domain follows these principles when defining use cases.

- ✅ Every use case has a clear business purpose.
- ✅ Every use case belongs to exactly one domain.
- ✅ Each use case represents a complete business capability.
- ✅ Infrastructure details are excluded.
- ✅ Use cases describe *what* happens, not *how* it is implemented.

---

# 🗺️ Use Case Map

```text
                     Identity Domain

                    Identity Lifecycle
                           │
        ┌──────────────────┼──────────────────┐
        │                  │                  │
        ▼                  ▼                  ▼
 Registration      Authentication      Authorization
        │                  │                  │
        ├──────────────┬───┴───────┬──────────┤
        ▼              ▼           ▼
 Passwords      Roles & Permissions  Account Lifecycle
```

---

# 📋 Use Case Catalogue

| ID | Use Case | Priority | Status |
|----|----------|----------|--------|
| UC-001 | Register Identity | High | ✅ Implemented (Batch-07) |
| UC-002 | Verify Identity | High | ⏸️ Pending — needs a verification-token capability (not yet built) |
| UC-003 | Authenticate Identity | High | ✅ Implemented (Batch-10) |
| UC-004 | Change Password | High | ✅ Implemented (Batch-12) |
| UC-005 | Reset Password | High | ⏸️ Pending — needs the same verification-token capability as UC-002 |
| UC-006 | Assign Role | Medium | ⏸️ Pending — needs a real `RoleRepository`; roles are currently embedded JSON on `IdentityModel`, no standalone Role management |
| UC-007 | Revoke Role | Medium | ⏸️ Pending — same blocker as UC-006 |
| UC-008 | Lock Identity | Medium | ✅ Implemented (Batch-13) |
| — | Unlock Identity *(uncatalogued companion to UC-008, no UC id assigned)* | — | ✅ Implemented (Batch-13) |
| UC-009 | Activate Identity | Medium | ✅ Implemented (Batch-11) |
| UC-010 | Deactivate Identity | Low | ✅ Implemented (Batch-15) |
| UC-011 | Get Identity Details | High | ✅ Implemented (Batch-14) |

**Summary: 7 of 11 catalogued use cases implemented (+ 1 uncatalogued companion). 4 pending:** UC-002, UC-005 (blocked on a verification-token capability), UC-006, UC-007 (blocked on real Role management). None of the four are scheduled — Story 04 (API layer) is starting first against the 7 implemented use cases.

---

# ⚡ UC-001 — Register Identity

## 🎯 Goal

Create a new trusted identity within AstroLearn AI.

### 👤 Primary Actor

Prospective User

### 📥 Inputs

- Email
- Password
- Actor Type

### 📤 Outputs

- Identity Created
- Verification Required

### ✅ Business Rules

- Email must be unique.
- Password must satisfy security policy.
- Actor Type must be valid.
- Identity begins in **Pending Verification** state.

### 📡 Domain Events

- IdentityRegistered

---

# ⚡ UC-002 — Verify Identity

## 🎯 Goal

Verify ownership of the registered identity.

### 👤 Primary Actor

Registered User

### 📥 Inputs

- Verification Token

### 📤 Outputs

- Identity Verified

### ✅ Business Rules

- Token must be valid.
- Token must not be expired.
- Identity status changes to Active.

### 📡 Domain Events

- IdentityVerified
- IdentityActivated

---

# ⚡ UC-003 — Authenticate Identity

## 🎯 Goal

Authenticate an existing identity.

### 👤 Primary Actor

Registered User

### 📥 Inputs

- Email
- Password

### 📤 Outputs

- Authenticated Identity

### ✅ Business Rules

- Identity must exist.
- Identity must be Active.
- Credentials must match.

### 📡 Domain Events

- IdentityAuthenticated *(optional future audit event)*

---

# ⚡ UC-004 — Change Password

## 🎯 Goal

Allow an authenticated identity to update its credentials.

### 👤 Primary Actor

Authenticated User

### 📥 Inputs

- Current Password
- New Password

### 📤 Outputs

- Updated Credentials

### ✅ Business Rules

- Current password must be correct.
- New password must satisfy password policy.
- New password must differ from the old password.

### 📡 Domain Events

- PasswordChanged

---

# ⚡ UC-005 — Reset Password

## 🎯 Goal

Recover access to an identity.

### 👤 Primary Actor

Registered User

### 📥 Inputs

- Reset Token
- New Password

### 📤 Outputs

- Password Updated

### ✅ Business Rules

- Reset token must be valid.
- Reset token must not expire.
- Identity must exist.

### 📡 Domain Events

- PasswordReset

---

# ⚡ UC-006 — Assign Role

## 🎯 Goal

Grant a business role to an identity.

### 👤 Primary Actor

Administrator

### 📥 Inputs

- Identity
- Role

### 📤 Outputs

- Updated Identity

### ✅ Business Rules

- Role must exist.
- Identity must exist.
- Duplicate role assignment is not allowed.

### 📡 Domain Events

- RoleAssigned

---

# ⚡ UC-007 — Revoke Role

## 🎯 Goal

Remove an existing role from an identity.

### 👤 Primary Actor

Administrator

### 📤 Outputs

- Updated Identity

### 📡 Domain Events

- RoleRevoked

---

# ⚡ UC-008 — Lock Identity

## 🎯 Goal

Temporarily block an identity.

### ✅ Business Rules

- Only Active identities can be locked.

### 📡 Domain Events

- IdentityLocked

---

# ⚡ UC-009 — Activate Identity

## 🎯 Goal

Restore an identity to Active status.

### 📡 Domain Events

- IdentityActivated

---

# ⚡ UC-010 — Deactivate Identity

## 🎯 Goal

Permanently deactivate an identity.

### 📡 Domain Events

- IdentityDeactivated

---

# ⚡ UC-011 — Get Identity Details

## 🎯 Goal

Retrieve trusted identity information.

### 👤 Primary Actor

Internal Domains

### 📤 Outputs

- Identity Summary

### ✅ Business Rules

- Identity must exist.
- Caller must be authorized.

---

# 📡 Event Flow

```text
Register Identity
        │
        ▼
IdentityRegistered
        │
        ▼
Verify Identity
        │
        ▼
IdentityVerified
        │
        ▼
IdentityActivated
        │
        ▼
Authenticate Identity
        │
        ▼
PasswordChanged
        │
        ▼
RoleAssigned
```

---

# 🚧 Out of Scope

The following use cases are intentionally excluded from the Identity Domain.

- Learning Progress
- Quiz Management
- Question Authoring
- Knowledge Upload
- AI Chat
- Analytics
- Flashcards
- Study Plans

These capabilities belong to other business domains.

---

# 🌱 Future Use Cases

The Identity Domain is designed to support additional capabilities without changing its core responsibility.

Examples include:

- Multi-Factor Authentication (MFA)
- Single Sign-On (SSO)
- Social Login
- Passwordless Authentication
- API Key Management
- Service Account Authentication
- Device Registration
- Session Management

---

# 📖 Summary

The Identity Domain owns the complete lifecycle of trusted identities.

Its use cases cover identity registration, authentication, authorization, credential management, role management, and account lifecycle operations.

Every future application service, REST endpoint, command, and workflow should trace back to one of these business use cases.

---

> ⭐ **Remember**
>
> **Business use cases define what the system must do.**
>
> APIs, controllers, databases, and frameworks are merely implementation mechanisms that fulfill these business capabilities.