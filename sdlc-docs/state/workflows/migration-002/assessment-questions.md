# Assessment questions (migration-002)

Second pass. Old Question 1 (obtain baseline and sources) is answered by `assessment-evidence.md`. Old Question 4 (Java 21 support) is closed: Boot 4.0.10 needs at least Java 17 (compatibility report row 21).

## Question 1
Which Spring Boot 4.x version is the second step's target? Versions that exist (evidence file, `git ls-remote`): 4.0.2 to 4.0.10, 4.1.0 to 4.1.3, 4.2.0. The Migration Guide says to upgrade to the latest maintenance release of 4.0, which is 4.0.10.

A) 4.0.10. Effect: the Migration Guide and the system-requirements page describe exactly this line, so every compatibility row has a source. Lowest risk of unsourced changes. (Recommended.)
B) 4.1.3. Effect: newer, but no source for it has been collected; rows could change and the assessment would need a second evidence pass.
C) 4.2.0. Effect: newest and least documented in the evidence; same extra evidence pass, higher risk.
X) Other (please describe after [Answer]: tag below)

[Answer]:

## Question 2
`serviceforge.cors.allowed-origin` (`application.properties:5`) is not read anywhere in `backend/src/main`; the CORS origin is hard-coded at `ServiceForgeApplication.java:22`. What should the migration do about it?

A) Leave it as it is (out of scope for the migration). Effect: no behaviour change; the unused key stays. (Recommended.)
B) Wire the property into the CORS configuration in the 3.5.16 step. Effect: behaviour could change if the property and the hard-coded value differ; adds work outside the migration.
X) Other (please describe after [Answer]: tag below)

[Answer]:

## Question 3
If Jackson 3 changes the default coercion that `Adr005JacksonPremiseTest` and `Adr017JacksonPremiseTest` record (compatibility rows 8 and 9), how should those tests be handled?

A) Keep the REST behaviour as it is: change the code or set `spring.jackson.use-jackson2-defaults=true` (Migration Guide, section "Jackson") to preserve it, and update a premise test only with a note that points to the ADR. Effect: REST contract unchanged; the property may be temporary. (Recommended.)
B) Stop and raise a superseding ADR before changing any premise test. Effect: slower, and the ADR owner decides; right if the default must change.
X) Other (please describe after [Answer]: tag below)

[Answer]:

## Question 4 (from review item RV-10)
May the 4.x step use the Boot 4 stop-gap modules: `spring-boot-starter-classic` and `spring-boot-starter-test-classic` (compatibility row 2), the `spring-boot-jackson2` module and the `spring.jackson.use-jackson2-defaults=true` property (rows 8, 9)? Question 3 option A already assumes the defaults property. The Migration Guide describes these as stop-gaps, and deprecated starters are to be removed later.

A) Not allowed, unless a step cannot pass its tests without one. In that case the step stops, the module is named with the reason in `transformation-notes.md`, and the owner decides before it is added. Effect: the result is on the real Boot 4 modules and needs no second migration; a step may take longer. (Recommended.)
B) Allowed as temporary aids during the step, each one recorded and removed before the step is called done. Effect: faster to green, but each removal is extra work and can be forgotten.
C) Allowed to stay in the finished 4.x state. Effect: smallest change now; keeps Jackson 2 behaviour and deprecated modules that a later Boot version removes, so a new migration is due.
X) Other (please describe after [Answer]: tag below)

If the answer is A, Question 3 option A changes: preserving Jackson 2 defaults by property needs the same owner decision.

[Answer]:

## Question 5 (from review item RV-11)
The compatibility report row 5 (Jakarta EE level under Spring Framework 7) is Unknown. The evidence gives Servlet 6.1, Tomcat 11 and Spring Framework 7.0.11 or above, but not the Jakarta EE level. The repo uses only `jakarta.annotation.PostConstruct` and `jakarta.validation.*`, and no `javax.*`. Should the level be sourced before approval?

A) Keep Unknown and settle it in the poc stage: read the Spring Framework 7 reference and check the first compile on the 4.x step. Effect: no extra evidence pass now; the risk is low because the repo imports are few and already `jakarta`. (Recommended.)
B) Collect another sourced page before approval (a product-session fetch of the Spring Framework 7 reference or the Boot 4.0 system-requirements dependency tables). Effect: row 5 can get a verdict now; one more evidence pass delays approval.
X) Other (please describe after [Answer]: tag below)

[Answer]:

## Owner answers (2026-12-14, recorded by the assistant on the owner's instruction, Rajagopal Aeruva)
- Approve the assessment as it stands (no reviewer re-check of RV-1..RV-3).
- Target 4.x version: 4.0.10.
- Stop-gap modules (spring-boot-starter-classic, spring-boot-jackson2): not allowed unless a step cannot pass without one (recommended option).
- Jakarta EE level stays Unknown until poc (recommended option).
- Questions 2 and 3 (CORS property, Adr005/Adr017 premise tests): recommended defaults stand (leave the property; preserve REST behaviour and note any test change against the ADRs).
