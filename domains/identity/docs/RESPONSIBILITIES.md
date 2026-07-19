# 🎯 Identity Domain Responsibilities

> *"Own the identity of every actor, establish trust, and protect the security boundary of AstroLearn AI."*

> [!NOTE]
>
> ## 📌 Domain Information
>
> | Property | Value |
> |----------|-------|
> | 🏛️ Domain | Identity |
> | 🎯 Focus | Business Responsibilities |
> | 👥 Owner | Identity Team |
> | 🟢 Status | Design Phase |
> | 🏗️ Architecture | Domain-Driven Design (DDD) |

---

# 🛡️ Purpose

This document defines the **business responsibilities**, **ownership**, and **boundaries** of the Identity Domain.

A clear definition of responsibilities ensures that:

- ✅ Business capabilities have a single owner.
- ✅ Domain boundaries remain stable.
- ✅ Coupling between domains is minimized.
- ✅ Future features are placed in the correct domain.

> ⭐ **Key Principle**
>
> A business capability should be owned by **one and only one domain**.

---

# 🎯 Primary Responsibility

The Identity Domain is responsible for establishing, verifying, and managing the identities of all actors interacting with AstroLearn AI.

Its responsibility begins when an identity is created and ends only when that identity is permanently removed from the platform.

The Identity Domain owns the complete lifecycle of digital identities.

---

# 📦 Business Capabilities Owned

The following capabilities are fully owned by the Identity Domain.

| ✅ Capability | Description |
|--------------|-------------|
| Identity Registration | Create new platform identities |
| Authentication | Verify actor credentials |
| Authorization | Determine access rights |
| Credential Management | Manage passwords and authentication credentials |
| Identity Verification | Verify ownership of an identity |
| Account Activation | Activate newly created identities |
| Account Suspension | Temporarily suspend identities |
| Account Deactivation | Permanently disable identities |
| Password Reset | Recover forgotten credentials |
| Password Change | Update existing credentials |
| Role Assignment | Assign business roles |
| Role Revocation | Remove business roles |
| Permission Management | Maintain authorization permissions |
| Identity Lookup | Retrieve trusted identity information |

---

# 🚧 Business Capabilities NOT Owned

The Identity Domain intentionally does **not** own the following responsibilities.

| ❌ Capability | Responsible Domain |
|--------------|-------------------|
| Learning Progress | Learning Domain |
| Study Plans | Learning Domain |
| Flashcards | Learning Domain |
| Quiz Questions | Question Domain |
| Question Bank | Question Domain |
| Assessments | Assessment Domain |
| Quiz Results | Assessment Domain |
| Knowledge Documents | Knowledge Domain |
| PDF Processing | Knowledge Domain |
| Embedding Generation | Integration Domain |
| AI Conversations | Integration Domain |
| Analytics & Reporting | Analytics Domain |

> ⚠️ **Architectural Rule**
>
> If a feature is unrelated to establishing or managing trust, it probably does **not** belong in the Identity Domain.

---

# 👥 Actor Management

The Identity Domain manages all platform actors.

Current actor types include:

- 👨‍🎓 Student
- 👨‍🏫 Teacher *(Future)*
- 👨‍👩‍👦 Parent *(Future)*
- 👨‍💼 Administrator *(Future)*
- 🤖 Background Worker *(Future)*
- 🔌 External Service *(Future)*

The Identity Domain authenticates these actors but does **not** manage their business-specific responsibilities.

---

# 🔐 Security Responsibilities

The Identity Domain is responsible for maintaining the trust boundary of AstroLearn AI.

Its security responsibilities include:

- Secure authentication
- Credential validation
- Password lifecycle management
- Identity verification
- Authorization
- Role management
- Permission evaluation
- Account lifecycle management

---

# 🤝 Collaboration Responsibilities

The Identity Domain collaborates with every business domain.

| 🤝 Domain | Responsibility |
|-----------|---------------|
| Knowledge | Confirm identity before accessing knowledge resources |
| Question | Associate authored questions with verified identities |
| Learning | Associate learning activities with verified identities |
| Assessment | Associate assessment attempts with verified identities |
| Analytics | Provide identity metadata for reporting |
| Integration | Authenticate external systems and services |

The Identity Domain provides trusted identity information but never performs another domain's business logic.

---

# 📜 Business Rules

The Identity Domain enforces the following high-level business rules.

### Rule 1

Every identity must be uniquely identifiable.

---

### Rule 2

Every authenticated request must originate from a verified identity.

---

### Rule 3

Only active identities may access protected resources.

---

### Rule 4

Authorization decisions are based on assigned roles and permissions.

---

### Rule 5

Credentials must never be exposed outside the Identity Domain.

---

### Rule 6

Identity lifecycle events must be auditable.

---

> ⭐ **Important**
>
> Business rules belong to the domain.
>
> Authentication libraries, JWT implementations, password hashing algorithms, and database technologies are implementation details—not business rules.

---

# 📡 Responsibilities Toward Other Domains

The Identity Domain exposes trusted identity services to the rest of the platform.

It guarantees that:

- ✅ Every returned identity is valid.
- ✅ Authentication decisions are consistent.
- ✅ Authorization rules are centrally enforced.
- ✅ Identity information is trustworthy.

Other domains should never implement their own authentication or authorization logic.

---

# 🚫 Responsibilities Explicitly Excluded

To preserve clear architectural boundaries, the Identity Domain will never own:

- ❌ Learning behaviour
- ❌ Assessment logic
- ❌ Knowledge management
- ❌ AI orchestration
- ❌ Analytics processing
- ❌ File storage
- ❌ Vector databases
- ❌ External API integrations

These capabilities belong to their respective domains.

---

# 🌱 Future Responsibilities

As AstroLearn AI evolves, the Identity Domain may expand to support:

- 🔐 Multi-Factor Authentication (MFA)
- 🌍 Single Sign-On (SSO)
- 🔑 OAuth / OpenID Connect
- 📱 Passwordless Authentication
- 🤖 Service Accounts
- 🔌 API Key Management
- ☁️ External Identity Providers
- 🛡️ Attribute-Based Access Control (ABAC)

These additions extend the domain while preserving its primary responsibility.

---

# 📖 Summary

The Identity Domain owns one business capability:

> **Establishing and managing trusted identities for every actor interacting with AstroLearn AI.**

Everything related to authentication, authorization, credentials, roles, permissions, and identity lifecycle belongs here.

Everything else belongs elsewhere.

---

> ⭐ **Remember**
>
> **A domain should be judged not by what it contains, but by what it deliberately refuses to own.**
>
> Clear boundaries today prevent architectural confusion tomorrow.