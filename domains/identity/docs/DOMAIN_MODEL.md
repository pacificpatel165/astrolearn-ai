# 🧩 Identity Domain Model

> *"Model the business concepts that establish trust, secure access, and manage identities within AstroLearn AI."*

> [!NOTE]
>
> ## 📌 Domain Information
>
> | Property | Value |
> |----------|-------|
> | 🏛️ Domain | Identity |
> | 📄 Document | Domain Model |
> | 👥 Owner | Identity Team |
> | 🟢 Status | Design Phase |
> | 🏗️ Architecture | Domain-Driven Design (DDD) |
> | 🎯 Aggregate Root | Identity |

---

# 🛡️ Purpose

This document describes the **business model** of the Identity Domain.

It defines:

- 🧩 Aggregates
- 🏷️ Entities
- 💎 Value Objects
- 🔗 Relationships
- 📡 Domain Events
- 📜 Business Invariants

This model represents the business language of the Identity Domain and is intentionally independent of implementation technologies.

> ⭐ **Key Principle**
>
> This is a **business model**, not a database model.

---

# 🎯 Design Goals

The Identity Domain Model has been designed with the following objectives:

- ✅ Model business concepts rather than technical objects.
- ✅ Keep the Aggregate Root small and focused.
- ✅ Encapsulate authentication and authorization logic.
- ✅ Support multiple actor types.
- ✅ Enable future platform growth without structural redesign.
- ✅ Preserve strong aggregate boundaries.

---

# 🏛️ Aggregate Overview

The Identity Domain contains one primary Aggregate Root.

```text
                    Identity Domain

                  +-------------------+
                  |     Identity      |
                  |  (Aggregate Root) |
                  +-------------------+
                           │
          ┌────────────────┼────────────────┐
          │                │                │
          ▼                ▼                ▼
   Value Objects      Entities        Domain Events
```

The Identity Aggregate owns all business rules related to trusted identities.

---

# 📦 Aggregate Root

## 🏛️ Identity

The **Identity** Aggregate represents a trusted actor within AstroLearn AI.

An Identity is responsible for:

- Establishing trust
- Authentication
- Authorization
- Identity lifecycle
- Role membership

It is the central business concept of the Identity Domain.

---

### Identity Structure

```text
Identity
│
├── IdentityId
├── ActorType
├── Email
├── Credential
├── Status
├── Roles
├── CreatedAt
└── UpdatedAt
```

> 💡 **Design Decision**
>
> The aggregate intentionally excludes profile information.
> Identity is responsible for trust—not personal information.

---

# 👤 Entities

Entities possess their own identity and lifecycle.

## 🏛️ Identity (Aggregate Root)

Represents a trusted actor.

---

## 👥 Role

Represents a business role assigned to an Identity.

Examples:

- Student
- Teacher
- Parent
- Administrator

Responsibilities:

- Groups permissions
- Simplifies authorization
- Represents business responsibilities

---

## 🔑 Permission

Represents an individual business capability.

Examples:

- View Knowledge
- Upload Document
- Create Question
- Review Question
- Manage Users

Permissions are assigned to Roles rather than directly to Identities.

---

# 💎 Value Objects

Value Objects have no identity of their own.
They are immutable and are compared by value.

---

## 🆔 IdentityId

Uniquely identifies an Identity.

---

## 📧 Email

Represents a validated email address.

Business rules include:

- Valid email format
- Normalized representation
- Case-insensitive comparison

---

## 🔒 Credential

Represents authentication credentials.

Contains business rules for:

- Password changes
- Credential validation
- Credential lifecycle

The Credential Value Object never exposes sensitive information.

---

## 👥 ActorType

Represents the category of actor.

Examples:

- Student
- Teacher
- Parent
- Administrator
- Background Worker
- External Service

Actor Type defines **who** the actor is.

---

## 🚦 IdentityStatus

Represents the current lifecycle state.

Possible states:

- Pending Verification
- Active
- Locked
- Deactivated

Only Active identities may access protected resources.

> ⭐ **Design Decision**
>
> The original model used "Suspended" for a temporarily blocked identity.
> Implementation replaced this with **Locked**, paired with a `LockReason`
> value object that records *why* and *by whom* the lock was applied
> (system-triggered, e.g. too many failed logins, vs. an admin security
> action). This captures more business detail than a flat "Suspended"
> status without adding another top-level state, so the code's model was
> kept and this document updated to match — see `ARCHITECTURE.md`'s
> Decision Log (ARCH-007).

---

# 🔗 Relationships

The Identity Domain uses the following relationships.

```text
                Identity
                    │
            assigned one or more
                    │
                    ▼
                  Role
                    │
            grants one or more
                    │
                    ▼
               Permission
```

This follows the Role-Based Access Control (RBAC) model.

---

## 👤 Profile Relationship

Profile information is intentionally **outside** the Identity Aggregate.

```text
Identity Aggregate

Identity
    │
    │ references
    ▼
 ProfileId

──────────────────────────────

Separate Aggregate

Profile
│
├── Display Name
├── Avatar
├── Language
├── Preferences
├── School
└── Grade
```

> ⭐ **Design Decision**
>
> Profile information changes frequently and is unrelated to authentication.
>
> Keeping Profile outside the Identity Aggregate preserves a clear separation of responsibilities and keeps the aggregate small.

---

# 📡 Domain Events

The Identity Aggregate records business events whenever important state changes occur. The
aggregate never publishes these events itself (see ARCHITECTURE.md's dependency rules) — it
only records them; the application layer will publish them once it exists.

> ⭐ **Design Decision**
>
> "Aggregate publishes" (the original wording) has been corrected to "Aggregate records."
> Publishing requires messaging infrastructure, which the domain layer is not allowed to
> depend on per ADR-001.

Implemented, one per real state-changing aggregate method:

```text
IdentityRegistered   — Identity.create()
IdentityActivated    — Identity.activate()
IdentityDeactivated  — Identity.deactivate()
IdentityLocked       — Identity.lock()
IdentityUnlocked     — Identity.unlock()
EmailChanged         — Identity.change_email()
PasswordChanged      — Identity.change_password()
RoleAssigned         — Identity.assign_role()
RoleRevoked          — Identity.revoke_role()
```

Not yet implemented, because the aggregate has no corresponding method yet:

```text
IdentityVerified   — depends on UC-002 (Verify Identity), not yet built
IdentityDeleted    — no deletion use case defined yet
```

An authentication/login event was deliberately left out — USE_CASES.md (UC-003) marks it
an "optional future audit event," not a confirmed requirement.

These events allow other domains to react without introducing direct dependencies.

---

# 📜 Business Invariants

The Identity Aggregate enforces the following invariants.

## ✅ Invariant 1

Every Identity must possess a unique IdentityId.

---

## ✅ Invariant 2

Every Identity must contain at least one authentication credential.

---

## ✅ Invariant 3

Only Active identities may authenticate successfully.

---

## ✅ Invariant 4

Every Identity must have exactly one ActorType.

---

## ✅ Invariant 5

Permissions are granted through Roles.

Permissions are never assigned directly to Identities.

---

## ✅ Invariant 6

Credentials must never leave the Identity Aggregate.

---

## ✅ Invariant 7

Profile information does not belong to the Identity Aggregate.

---

# 🧠 Ubiquitous Language

The Identity Domain uses the following business terminology.

| 🏷️ Business Term | Meaning |
|------------------|---------|
| Identity | Trusted actor within AstroLearn AI |
| Actor | Any participant interacting with the platform |
| Credential | Authentication information |
| Role | Collection of business permissions |
| Permission | Authorization to perform a business capability |
| Identity Status | Current lifecycle state |
| Profile | Personal information associated with an Identity |

Using consistent terminology ensures clear communication between developers and domain experts.

---

# 📐 Design Decisions

The following architectural decisions shape the Identity Domain Model.

| Decision | Rationale |
|----------|-----------|
| Identity is the Aggregate Root | Represents the business concept of trust |
| Profile is a separate Aggregate | Prevents aggregate growth and responsibility creep |
| RBAC authorization | Flexible and scalable permission management |
| Value Objects are immutable | Improves consistency and reduces bugs |
| Business model is technology-independent | Keeps the domain free of infrastructure concerns |

---

# 🌱 Future Evolution

The model has been designed to support future enhancements.

Examples include:

- 🔐 Multi-Factor Authentication
- 🌍 Single Sign-On
- ☁️ External Identity Providers
- 🤖 Service Accounts
- 🔌 API Keys
- 🛡️ Attribute-Based Access Control (ABAC)

These capabilities can be added without redesigning the Aggregate Root.

---

# 📖 Summary

The Identity Domain Model defines the core business concepts responsible for trust within AstroLearn AI.

At the center of the model is the **Identity Aggregate**, supported by carefully designed Entities and Value Objects.

The model intentionally separates authentication concerns from profile information, ensuring a focused, maintainable, and scalable domain.

---

> ⭐ **Remember**
>
> **The Domain Model represents the business—not the database.**
>
> Every class implemented later should reflect the concepts described in this document, not the persistence technology used to store them.