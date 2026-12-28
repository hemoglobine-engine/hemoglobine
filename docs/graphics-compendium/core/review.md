# Review procedure

1. **Describe the view.** Pick the route, obstacle and strongest cue. Record camera transform, FOV axis, aspect ratio, output size, exposure policy, time, renderer revision and seed. Write the intended read before capturing.
2. **Build in layers.** Save blockout, unlit colour, lit scene without optional filters, final world and final UI. Use the same pose for every pass. Lock exposure or replay its history. Keep an ordinary view and the worst occlusion.
3. **Check movement.** Record a slow pan, a walk past the dominant edge and a fast turn. Review once at speed and once frame by frame. Include a bright-to-dark crossing, a close wall and a distant silhouette. A still cannot establish shimmer or adaptation.
4. **Measure the output.** Use lossless RGB SDR captures in a consistent display transform. Compare like scenes and log differences. A reference distribution describes one image. It never approves a different composition automatically.
5. **Test the review itself.** In a duplicate, hide the landmark, double one wall’s UV scale or put bright particles across the route. The relevant check should fail. Restore the baseline and retest.
6. **Decide.** Use [the review sheet](../examples/review.md). A pass needs evidence for each applicable check. Write why any check was skipped. A blocker stays open until the same view is rerun. If an intentional exception improves the result, amend the project brief.

Keep approved captures with your game. The rules of this guide come from still pictures. No playable scene was measured for them.
