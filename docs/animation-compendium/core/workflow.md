# From plan to proof

Open the linked rules at each step. The complete chapter text governs every check and exception.

## Before motion

1. **Prove the axes.** Use the [contract](../chapters/01-contract.md) for axis conversion, joint signs, terms and measurements. Convert at the boundary. Pass AXES-1 through AXES-5 in the rest pose. Save the measured [RIG-1 sheet](../chapters/04-rig.md#rig-1-fill-in-the-rig-sheet-before-any-motion).
2. **Plan the action.** Follow [WORK-1 through WORK-4](../chapters/02-work-order.md). Write the root path, timed phases, contacts, flight, holds and return pose for every part. Use named reference frames and verify signed directions numerically.
3. **Build from the task files.** Port the supplied code where available. Generate frames from events, goals and curves. Apply [WORK-10](../chapters/02-work-order.md#work-10-do-not-invent-numbers) to every constant.

## Before accepting motion

4. **Capture every frame.** Follow [WORK-5](../chapters/02-work-order.md#work-5-measure-the-running-program) and [CHECK-1 through CHECK-3](../chapters/13-checks.md). Record world positions after blending, IK and physics at 60 fps or higher. Capture at least 2.5 strides or the complete action with 0.5 s on each side. Include standing at both ends of a jump.
5. **Run the applicable checks.** Use the exact schemas, limits and exceptions in [CHECK-1 through CHECK-7](../chapters/13-checks.md). Run both checks for a full body with hand interaction or first-person view.

   | Scope | Command |
   |---|---|
   | Biped body | `python3 code/check.py motion.json` |
   | Hand contact, held objects or first person | `python3 code/check_hands.py hands.json` |
   | Other bodies | Implement the checks in [Animals](../chapters/12-animals-chains-ragdolls.md). |

6. **Prove failures are detected.** Apply CHECK-5 and WORK-12 to copies. Keep the checks intact under CHECK-6. Require exit 0 and zero FAILs. Fix or explain every WARN.
7. **Inspect and repair.** Follow [WORK-6 through WORK-12](../chapters/02-work-order.md) and CHECK-4. Answer the fixed questions on timed front and side sheets. Use [FIX-1](../chapters/14-symptoms.md) to isolate one cause per round. Recheck for regressions.
8. **Report the evidence.** Include gate output, planted faults and results, picture answers, before/after measurements, unsourced values, known differences, untested items and unmet rule IDs.
