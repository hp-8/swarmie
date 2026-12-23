<template>
  <div class="legal page">
    <header class="rail">
      <router-link to="/" class="brand-mark">
        <span class="dot"></span>
        <span class="brand-text">SWARMIE</span>
      </router-link>
      <span class="rail-context">/ privacy</span>
      <router-link to="/" class="rail-far">← home</router-link>
    </header>

    <main class="doc">
      <h1 class="doc-title h-display">Privacy Policy</h1>
      <p class="doc-meta">Last Updated: December 23, 2026</p>

      <section>
        <h2>1. Introduction</h2>
        <p>This Privacy Policy explains how Swarmie ("we", "us", "our") collects, uses, stores, and protects information when you use the Service.</p>
        <p>By using Swarmie, you acknowledge the practices described in this Privacy Policy.</p>
      </section>

      <section>
        <h2>2. Information We Collect</h2>
        <h3>Content You Submit</h3>
        <p>We may collect:</p>
        <ul>
          <li>Startup ideas</li>
          <li>Product descriptions</li>
          <li>Positioning statements</li>
          <li>Launch information</li>
          <li>Investor pitch materials</li>
          <li>Uploaded PDF content</li>
          <li>Feedback submitted through the platform</li>
        </ul>
        <h3>Generated Results</h3>
        <p>We may store:</p>
        <ul>
          <li>AI-generated reports</li>
          <li>Verdicts</li>
          <li>Objections</li>
          <li>Simulations</li>
          <li>Recommendations</li>
          <li>User feedback on generated outputs</li>
        </ul>
        <h3>Usage Information</h3>
        <p>With your consent where required, we may collect:</p>
        <ul>
          <li>Browser type</li>
          <li>Device information</li>
          <li>IP address</li>
          <li>Pages viewed</li>
          <li>Session activity</li>
          <li>Performance metrics</li>
          <li>Analytics events</li>
        </ul>
        <h3>Technical Information</h3>
        <p>We may collect information necessary for security, abuse prevention, debugging, and service reliability.</p>
      </section>

      <section>
        <h2>3. What We Do Not Intentionally Collect</h2>
        <p>Please do not submit:</p>
        <ul>
          <li>Passwords</li>
          <li>API keys</li>
          <li>Access tokens</li>
          <li>Financial account information</li>
          <li>Medical information</li>
          <li>Government identification numbers</li>
          <li>Customer databases</li>
          <li>Sensitive personal information</li>
          <li>Confidential information you are not authorized to share</li>
        </ul>
      </section>

      <section>
        <h2>4. Pitches and Uploaded Files</h2>
        <p>Uploaded PDF files are processed to extract text required for analysis.</p>
        <p>If you give us a website link, we fetch that public page once and treat its text as your pitch. If you paste an AI chat, everything you paste is processed, so remove anything private first.</p>
        <p>Raw uploaded files are not retained after processing unless explicitly stated otherwise in a future product feature.</p>
        <p>While a review runs, and for up to one hour after so you can open your results, we hold your pitch, the panel’s reactions and your report on our servers. That copy is then deleted automatically.</p>
        <p>If you accept analytics, we also store your pitch text, the parsed pitch, the report and the reviewers' reactions in our database (Supabase). We use them to run and improve Swarmie, for example to check the quality of reports, and only in aggregate. We never sell or share your pitches, and we never publish them. Only the Swarmie backend can read this data, not other users. If you decline analytics, your pitch is not stored in this database.</p>
        <p>You can ask us to delete a stored pitch and its report at any time by emailing <a href="mailto:hpatadi07@gmail.com">hpatadi07@gmail.com</a> with the link to your results page.</p>
      </section>

      <section>
        <h2>5. Using Swarmie from Claude and Other AI Apps (MCP)</h2>
        <p>You can connect Swarmie to Claude, Anthropic's AI assistant, or to another app that supports MCP. This section says Claude, and applies to any such app. Connecting requires signing in to your Swarmie account and approving access on our consent screen. Claude then receives an access token that lets it start reviews, read their results, and ask reviewers follow-up questions on your behalf, using your account and your review credits.</p>
        <p><strong>What we receive.</strong> Only what Claude sends when it calls a Swarmie tool: the pitch text, the review type and panel size, and any follow-up questions to a reviewer. Claude writes these from your conversation, so they may be a summary or paraphrase of what you typed. We do not receive the rest of your Claude conversation, your other files or connected apps, or Claude's own replies. We also receive your account identity (from the access token) and standard request data such as IP address, timestamps and which app made the call. We send Google Analytics an anonymous count of reviews per app, with nothing about you or your pitch.</p>
        <p><strong>What we store.</strong> Reviews started from Claude are stored like reviews on the website with analytics accepted: the pitch text, the parsed pitch, the report, the reviewers' reactions, and any follow-up chats, linked to your account and marked as started from Claude. We use this data to run the Service, to show you your results, and to improve review quality in aggregate. The connector itself is a pass-through and keeps no data of its own.</p>
        <p><strong>What we do not do.</strong> We do not sell or share connector data, publish your pitches, or use them to train AI models. Anthropic's handling of your Claude conversations is governed by Anthropic's own privacy policy, not this one.</p>
        <p><strong>Retention and control.</strong> Connector data is kept on the same terms as other review data (see Data Retention). You can disconnect at any time in Claude's connector settings, which stops further access; reviews already run stay stored until you ask us to delete them. To delete a review, email <a href="mailto:hpatadi07@gmail.com">hpatadi07@gmail.com</a> with its results link or the job ID shown in Claude.</p>
      </section>

      <section>
        <h2>6. How We Use Information</h2>
        <p>We use information to:</p>
        <ul>
          <li>Provide the Service.</li>
          <li>Generate reports and analyses.</li>
          <li>Improve product quality.</li>
          <li>Monitor performance.</li>
          <li>Detect abuse and fraud.</li>
          <li>Maintain security.</li>
          <li>Develop new features.</li>
          <li>Generate aggregated and anonymized analytics.</li>
        </ul>
      </section>

      <section>
        <h2>7. AI Processing</h2>
        <p>To provide analyses and simulations, submitted content may be processed by third-party AI providers.</p>
        <p>These providers may receive portions of submitted content necessary to perform requested processing.</p>
        <p>AI-generated outputs are produced using machine learning systems and may not always be accurate.</p>
      </section>

      <section>
        <h2>8. Service Providers</h2>
        <p>We may use third-party providers including:</p>
        <ul>
          <li>Anthropic</li>
          <li>Google (AI processing, Google Analytics)</li>
          <li>Microsoft (Clarity)</li>
          <li>OpenRouter</li>
          <li>Render (backend hosting)</li>
          <li>Stripe (payments)</li>
          <li>Supabase (database and sign-in)</li>
          <li>Vercel (website hosting)</li>
        </ul>
        <p>Providers may change as the Service evolves.</p>
      </section>

      <section>
        <h2>9. Legal Bases for Processing (GDPR)</h2>
        <p>Where GDPR applies, we process information under one or more of the following legal bases:</p>
        <ul>
          <li>Performance of a contract.</li>
          <li>User consent.</li>
          <li>Compliance with legal obligations.</li>
          <li>Legitimate business interests.</li>
          <li>Protection of the Service and users.</li>
        </ul>
      </section>

      <section>
        <h2>10. Cookies and Analytics</h2>
        <p>We use essential technologies necessary for the operation of the Service.</p>
        <p>With your consent we use Google Analytics 4 (traffic sources, page views, feature usage), Microsoft Clarity (heatmaps and session recordings, with pitch text masked), and Vercel Web Analytics and Speed Insights (page views and performance). Visitors in the EU/EEA, UK and Switzerland are asked first, and these load only after "Accept all". Elsewhere they are on by default; turn them off anytime via "Cookie settings" in the footer.</p>
        <p>For every visit, we also keep an anonymous count of arrivals from AI assistants (such as ChatGPT or Claude). When a request comes from one, our server sends Google Analytics two facts: which assistant, and which page was opened. It uses no cookie, and includes no IP address, device details or identifier for you.</p>
        <p>Where required by law, analytics, fingerprinting, and non-essential tracking technologies operate only after user consent.</p>
        <p>Users may withdraw consent at any time through browser controls or available consent settings.</p>
      </section>

      <section>
        <h2>11. Data Retention</h2>
        <p>We retain information only as long as reasonably necessary for:</p>
        <ul>
          <li>Service delivery.</li>
          <li>Security.</li>
          <li>Abuse prevention.</li>
          <li>Product improvement.</li>
          <li>Legal compliance.</li>
        </ul>
        <p>Data may be deleted, anonymized, or aggregated after it is no longer needed.</p>
      </section>

      <section>
        <h2>12. Security</h2>
        <p>We implement reasonable administrative, technical, and organizational safeguards designed to protect information.</p>
        <p>However, no internet-based service can guarantee absolute security.</p>
        <p>Users submit information at their own risk.</p>
      </section>

      <section>
        <h2>13. International Data Transfers</h2>
        <p>Information may be processed and stored in countries outside your country of residence.</p>
        <p>Where required by applicable law, we implement appropriate safeguards for international transfers.</p>
      </section>

      <section>
        <h2>14. Your Rights</h2>
        <p>Depending on your location, you may have rights including:</p>
        <ul>
          <li>Access</li>
          <li>Correction</li>
          <li>Deletion</li>
          <li>Restriction</li>
          <li>Objection</li>
          <li>Data portability</li>
          <li>Withdrawal of consent</li>
        </ul>
        <p>Requests may be submitted to: <a href="mailto:hpatadi07@gmail.com">hpatadi07@gmail.com</a></p>
        <p>We may verify identity before fulfilling requests.</p>
      </section>

      <section>
        <h2>15. California Privacy Rights</h2>
        <p>We do not sell personal information.</p>
        <p>California residents may request access, correction, and deletion rights as provided by applicable law.</p>
      </section>

      <section>
        <h2>16. Children's Privacy</h2>
        <p>Swarmie is not directed toward children.</p>
        <p>Users must be at least 16 years old or the minimum age required under applicable law.</p>
        <p>We do not knowingly collect personal information from children.</p>
        <p>If we learn that we have collected personal information from someone under 16, we will delete it. If you believe a child has used Swarmie, contact <a href="mailto:hpatadi07@gmail.com">hpatadi07@gmail.com</a>.</p>
      </section>

      <section>
        <h2>17. Future Features</h2>
        <p>As Swarmie evolves, additional features, integrations, accounts, community-signal systems, or AI providers may be introduced.</p>
        <p>This Privacy Policy may be updated to reflect those changes.</p>
      </section>

      <section>
        <h2>18. Changes to This Policy</h2>
        <p>We may update this Privacy Policy from time to time.</p>
        <p>The latest version will always be available through the Service and will include an updated effective date.</p>
      </section>

      <section>
        <h2>19. Contact</h2>
        <p>For privacy-related questions or requests:</p>
        <p>Email: <a href="mailto:hpatadi07@gmail.com">hpatadi07@gmail.com</a></p>
      </section>

      <p class="doc-disclaimer">
        Swarmie generates AI-produced reactions and analyses. These outputs are synthetic, are not generated by real users or investors, and should not be interpreted as predictions of real-world outcomes.
      </p>
    </main>
  </div>
</template>

<script setup>
// static legal page
</script>

<style scoped>
.legal { color: var(--ink); background: var(--paper); min-height: 100vh; }
.rail {
  display: flex; align-items: center; gap: var(--space-4);
  padding: var(--space-3) var(--space-6); border-bottom: 1px solid var(--rule);
}
.brand-mark { display: inline-flex; align-items: center; gap: var(--space-2); font-family: var(--font-mono); font-size: var(--text-xs); font-weight: 600; letter-spacing: 0.22em; }
.brand-mark .dot { width: 8px; height: 8px; border-radius: 50%; background: var(--accent); box-shadow: 0 0 14px var(--accent); }
.rail-context { font-family: var(--font-mono); font-size: var(--text-xs); letter-spacing: 0.08em; color: var(--ink-2); }
.rail-far { margin-left: auto; font-family: var(--font-mono); font-size: var(--text-xs); color: var(--ink-2); }
.rail-far:hover { color: var(--ink); }

.doc { max-width: 720px; margin: 0 auto; padding: var(--space-7) var(--space-6) var(--space-9); }
.doc-title { font-size: clamp(32px, 6vw, 52px); font-weight: 500; margin: 0 0 var(--space-2); }
.doc-meta { font-family: var(--font-mono); font-size: var(--text-xs); color: var(--ink-3); margin: 0 0 var(--space-6); }
.doc section { margin-bottom: var(--space-5); }
.doc h2 { font-family: var(--font-mono); font-size: var(--text-sm); letter-spacing: 0.08em; text-transform: uppercase; color: var(--ink); margin: 0 0 var(--space-2); }
.doc h3 { font-family: var(--font-body); font-size: var(--text-sm); font-weight: 600; color: var(--ink); margin: var(--space-3) 0 var(--space-1); }
.doc p, .doc li { font-family: var(--font-body); font-size: var(--text-sm); line-height: 1.6; color: var(--ink-2); }
.doc p { margin: 0 0 var(--space-2); }
.doc ul { margin: var(--space-2) 0; padding-left: var(--space-5); display: flex; flex-direction: column; gap: 6px; }
.doc a { color: var(--accent-bright); text-decoration: underline; text-underline-offset: 2px; }
.doc a:hover { color: var(--accent); }
.doc-disclaimer { margin-top: var(--space-7); padding-top: var(--space-4); border-top: 1px solid var(--rule); font-style: italic; color: var(--ink-3); }
</style>
