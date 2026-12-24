# Engineering principles - what every recommendation is checked against

Read before you recommend anything: an option at position 1, a drafted answer, a
proposal, a fix. An option that breaks one of these is never the recommended
one, whoever proposed it; if it is offered at all, its text says what it gives
up. The user may still choose it (a deferral, an accepted deviance): this binds
what you recommend, not what the user decides.

1. **Fix the cause in the file that owns it.** Where you may not write that
   file, recommend the route that gets it fixed there (a finding,
   `/sdlc:repair`), never an option that ends with the defect known and left in
   place.
2. **A test checks the promise its subject makes to its caller.** What a called
   function does on the way is part of keeping that promise, so test data is
   never shaped to avoid it. A fake that `mock_policy` declares is a choice, not
   avoidance.
3. **Test data is realistic**: built from the real schemas, every reference held
   by the item and in the direction a real one holds it, at a size where
   size-dependent behaviour shows.
4. **A wrong result stays red and is reported.** Never loosen an assertion, skip
   a test or widen a gate to get to green.
5. **One owner per fact.** Every other place points to it, or holds a copy that
   names its source and is refreshed from it.
6. **No silent cut or approximation.** A cap, a sample or a shortcut stands in
   the contract, and the result says what was left out. Where callers need
   different things, exact and complete is the default.
7. **What several callers use is specified for all of them**, not for the one in
   view.
