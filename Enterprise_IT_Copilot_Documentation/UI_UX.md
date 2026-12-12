# UI/UX Specification
## Enterprise IT Support Copilot

- **Status:** Visual direction established from user-provided references
- **Target:** Desktop-first, landscape web application
- **Design direction:** Calm, polished, light enterprise workspace with professional,funky and playful identity
- **Primary experience:** IT support conversation with persistent conversation history
- **Design priority:** Avoid generic AI-generated SaaS/dashboard styling. The interface must feel deliberately art-directed, product-specific and credible.

---

## 1. Reference interpretation

The supplied references establish two complementary directions:

### Reference A — AVIERA website
Use as inspiration for:
- Confident deep navy and blue brand accents somewhere in the bg gradients.
- Strong contrast between dark blue/black brand elements and restrained light content areas.
- Clear typographic hierarchy and generous composition.
- A premium, carefully composed enterprise product feel.

Do **not** copy its marketing landing page, pricing section, brand name, canvas editor or dark full-page layout.

### Reference B — AI Agent mobile application *Copy most of the part of this
Use as inspiration for:
- Soft, airy, light-colored backgrounds same like this exact colors.
- The friendly illustrated AI assistant character as a recognizable product element same exact colkor and style, make it by ur own, use any tech stack to create it, dont take ss and add as image.
- funky cool human chat bubbles and a clean message composer.
- A welcoming first-use experience and a conversational rather than dashboard-first interaction.
- like i want the part of the chat look just like this the bg the robot chat interface just like this the font the tailing the chat bubble the colors etc everything.

Adapt it to a desktop/landscape web application. Do not reproduce the mobile device frame, health-specific content, health metrics or product recommendations.

### Combined direction
The product should feel like a refined desktop IT support workspace: the chat whole interface like Reference B, with the confident blue/navy and black  identity and visual discipline of Reference A like use them as gradients used in Reference B. On the chat history panel you can use the blobs of navy and white or blue and the blobs/ gradients just like the backdrop of reference B. The mascot should make the assistant approachable with making the application look less but childish with some fancy looks.

---

## 2. Color system

Use a light theme as the default. Do not use a pure-white page background.

Suggested starting tokens; adjust only if needed for accessible contrast:

| Token | Suggested value | Usage |
|---|---|---|
| `app-canvas` | `#F1F5F4` | Main application background; pale neutral with a slight cool/mint character |
| `surface` | `#FAFBF8` | Chat and content surfaces; warm off-white, not pure white |
| `surface-blue` | `#E8F0F8` | Sidebar and selected navigation surfaces |
| `surface-mint` | `#E8F2EC` | Subtle secondary surface for welcome area or calm status context |
| `ink` | `#17212D` | Main text |
| `ink-muted` | `#65717D` | Secondary text |
| `navy` | `#101D35` | Brand anchor, selected dark elements and strong contrast |
| `blue` | `#2858B8` | Primary actions, links and active states |
| `blue-hover` | `#214A9C` | Primary action hover state |
| `line` | `#D5DEE3` | Dividers, input outlines and card boundaries |
| `success` | `#28734F` | Verified/resolved status |
| `warning` | `#9A681A` | Waiting/approval status |
| `danger` | `#A63D3D` | Failed/blocked status |

Color rules:

- Use soft, solid pale blue, warm off-white, orange, pink and muted mint surfaces.
- Do not use harsh, high-contrast or multi-stop gradients.
- Avoid neon, rainbow, purple/black, generic pastel rainbow palettes and excessive colored status treatments.
- Do not make every component blue. Use color purposefully.
- Status must also be communicated with text, not color alone.
- Check text and control contrast for accessibility.

---

## 3. Typography

- Use a considered, readable sans-serif with a professional editorial feel.
- Preferred starting choice: **IBM Plex Sans**. A similarly restrained alternative may be used if licensing or loading constraints require it.
- Do not use Inter, Geist or Space Grotesk.
- Establish hierarchy through size, weight, spacing and line length rather than oversized marketing headings.
- Use tabular numerals for ticket IDs, timestamps and diagnostic values where useful.
- Avoid excessively tiny secondary text.

---

## 4. Shape, spacing and surfaces

- Use crisp geometry and restrained corner radii, generally around 4–8px.
- Avoid very rounded, pill-shaped containers and excessively soft corners.
- Use thin borders and tonal surface changes to establish hierarchy.
- Do not rely on drop shadows to separate every panel.
- Avoid stacked cards inside cards.
- Use a consistent spacing scale and align content to a clear desktop grid.
- Use subtle, functional transitions only when they communicate a state change. No decorative hover animation.

---

## 5. Desktop layout

Design for a landscape desktop viewport first (reference target: approximately 1440px wide), then make it responsive for smaller laptop/tablet widths.

### Overall shell

A three-region workspace is recommended:

1. **Left navigation and conversation history** — persistent, approximately 260–290px wide on a standard desktop.
2. **Main support conversation** — the dominant area, flexible width.
3. **Optional contextual panel** — approximately 280–320px, collapsible; shows issue details, agent progress, sources, diagnostics or ticket information when relevant.

Do not force the right panel to remain open at all times. The conversation should retain enough width to read comfortably.

### Left sidebar

Include:
- Product wordmark and compact product identity.
- A clear **New conversation** action.
- Conversation history grouped by useful time periods (for example Today, Yesterday, Previous 7 days).
- Conversation title generated from the issue, not generic “New Chat” repeated everywhere.
- Active conversation state.
- Search history if practical.
- A clear way to open **My Tickets**.
- Role-appropriate navigation for support engineers/admins.
- Current user identity and account menu near the bottom.

Conversation history must remain visible on desktop and use the same restrained theme. It must not look like a copied generic ChatGPT sidebar.

### Main conversation area

**First-use / empty state**
- Place a distinctive, friendly AI assistant illustration near the center/top of the conversation area.
- The character should be a custom, simple, polished vector-style assistant mascot inspired by the supplied mobile reference: compact rounded robot/chat form, expressive face, controlled cyan/blue accent and a small support/IT visual cue.
- It must not be a stock emoji, generic sparkle, random 3D AI head or childish cartoon.
<!-- - Keep the illustration static or use only very subtle purposeful motion. Do not animate continuously. -->
- Add a short, direct welcome heading and a sentence explaining that the user can describe a workplace IT issue.
- Provide a small set of text-based suggested prompts such as Wi-Fi issue, application not opening, device/peripheral problem and account access. These should be compact suggestions, not a row of three feature cards.

**Active conversation**
- Clear chat header with conversation title, category/issue label and current status.
- Employee messages and copilot responses must be visually distinct but restrained.
- Assistant response should support readable paragraphs, numbered troubleshooting steps, inline code/diagnostic values and source references.
- Show agent activity in a compact, human-readable sequence (e.g. “Classifying issue”, “Searching IT knowledge”, “Network specialist checking connectivity”). Do not expose raw chain-of-thought or private internal reasoning.
- Distinguish retrieved knowledge, simulated tool results, suggested actions, approval requests and verification outcomes.
- Show a clear resolution summary or escalation handoff.

### Message composer

- Anchor the composer near the bottom of the main conversation region.
- Use a clear multiline input with a restrained border and a visible send control.
- Include only functional attachment/upload controls if document or screenshot upload is supported.
- Provide a short hint that users should not enter passwords or one-time codes.
- Support keyboard submission and accessible focus states.
- Do not use an oversized floating glass panel or excessive pill styling.

### Optional right context panel

Use this panel contextually for:
- **Issue summary:** category, priority, affected service/device and current state.
- **Agent workflow:** current specialist, completed steps and pending next step.
- **Knowledge sources:** source filename/title, page/section and a way to inspect the relevant excerpt.
- **Diagnostics:** simulated diagnostic name, outcome, timestamp and concise evidence.
- **Action approval:** exact proposed action, reason, impact and Approve/Reject controls.
- **Ticket details:** ticket ID, status, priority, assigned queue and timeline.

The panel must be grounded in actual workflow data. Do not show fake activity or decorative analytics.

---

## 6. Required product screens and states

### A. Sign-in
- Clean, light, brand-consistent sign-in page.
- Clear product identity and concise explanation.
- Form validation and useful error states.
- Demo role access only if explicitly configured for local development.
- Do not expose demo credentials in a public/production interface.

### B. New support conversation
- Welcoming assistant illustration.
- Clear invitation to describe the issue.
- Compact suggested issue prompts.
- Persistent conversation history on the left.

### C. Active troubleshooting conversation
- Message thread.
- Agent activity/status.
- Retrieved source citations.
- Diagnostic result presentation.
- Follow-up questions.
- Suggested next steps.

### D. Approval request
- Clearly state the exact simulated action.
- Explain why it is being proposed and what it changes in the simulated environment.
- Separate Approve and Reject actions.
- Show pending, approved, rejected, expired and execution states.
- Never make an action appear to have executed before backend confirmation.

### E. Resolution
- Summarize what was checked and what resolved the issue.
- Show verification result distinctly.
- Offer a sensible next step such as confirming the issue is fixed or viewing the related ticket.

### F. Escalation / ticket creation
- Explain why human support is needed.
- Show ticket ID and current status.
- Summarize troubleshooting already attempted.
- Make the handoff evidence easy to inspect.

### G. My Tickets
- Useful list/table with ticket ID, subject, category, priority, status and last update.
- Search/filter only where functional.
- Clear ticket detail and event history.
- Employee sees only their tickets.

### H. Support engineer workspace
- Prioritized ticket queue.
- Filters for status/category/priority where implemented.
- Ticket detail with conversation summary, sources and diagnostic evidence.
- Assign, update status, request information and add internal note according to role permissions.

### I. Admin / knowledge management
- Upload and manage approved knowledge documents if enabled.
- Show ingestion status and source metadata.
- Audit events and demo user/role management where implemented.
- Keep this functional and restrained; do not turn it into a decorative analytics dashboard.

---

## 7. Product-specific interaction and content rules

The interface must make these distinctions obvious:
- AI-generated explanation vs. retrieved source evidence.
- Recommendation vs. tool execution.
- Simulated diagnostic result vs. real device/network state.
- Action accepted by an API vs. verified issue resolution.
- AI-managed workflow vs. human support action.

Required visible states:
- Thinking/working (brief, honest status only).
- Retrieving knowledge.
- Specialist selected.
- Diagnostic running/completed/failed.
- Approval required/pending/approved/rejected/expired.
- Verification passed/failed/inconclusive.
- Ticket created/updated/escalated.
- Error or provider unavailable.

Do not reveal hidden reasoning or internal chain-of-thought. Show concise action summaries and evidence instead.

---

## 8. Explicit anti-patterns — do not use

This section is a high-priority design constraint. The user explicitly rejects generic AI-generated website styling. Do not introduce these patterns, even if a starter template or UI library provides them by default.

### Visual effects and decoration
- No harsh gradients.
- No radial gradient orbs.
- No dot grids or decorative background grids.
- No neon colors.
- No rainbow coloring.
- No liquid glass / glassmorphism.
- No generic purple-and-black AI theme.
- No pure-white page background.
- No excessive drop shadows.
- No colored left stripe used as a generic card accent.
- No animated arrows.
- No decorative hover animations.
- No sparkle icons or sparkle decoration.
- No emojis used as interface icons or mascot substitutes.

### Layout and component clichés
- No Bento grids.
- No three feature cards in a row.
- No three-tier pricing section.
- No fake pricing or subscription plans.
- No fake testimonials or invented customer logos.
- No terminal-window mockups used as decoration.
- No excessive pill buttons or soft, inflated corner radii.
- No card-inside-card nesting as the default layout.
- No marketing-site sections unrelated to the working support product.

### Iconography and typography
- Do not use Lucide icons.
- Do not use Inter, Geist or Space Grotesk.
- Do not use check-mark bullets as a decorative feature-list style.
- Do not use generic sparkle/AI glyphs.
- Use a restrained, consistent icon approach: custom simple SVGs or a small purpose-built icon set. Icons must be meaningful, accessible and visually consistent.

### Loading and motion

- No looping decorative animation.
- No hover animation for visual flair.
- Use simple progress text, a restrained spinner or a clearly labeled activity state when loading is necessary. Do not leave users without feedback.

### Copywriting and marketing clichés
- Do not use the “It's not X, it's Y” contrast-copy formula.
- Avoid em dashes. Prefer commas, periods, colons or parentheses.
- Do not invent claims, metrics, customer counts, testimonials or product capabilities.
- Avoid generic AI buzzwords in headings. Use concrete IT support language.

---

## 9. Visual quality bar

The finished interface should look like a considered, professionally designed enterprise product:
- Calm, light, readable and spacious without looking empty.
- Distinctive through its mascot, typography, composition and restrained blue/navy identity.
- Product-first rather than marketing-first.
- Consistent across chat, ticket and admin screens.
- Dense enough to be useful for IT support, but not visually cluttered.
- Responsive without losing the left-side conversation-history concept on normal desktop widths.

Before considering the UI complete, compare every screen against this specification and remove template defaults that violate the anti-pattern list.
