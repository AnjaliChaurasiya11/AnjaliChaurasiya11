# Contribution space station expedition — setup

The contribution card tracks your actual rolling GitHub contribution calendar, not random data.

1. Extract this ZIP into the root of your existing profile repository, `AnjaliChaurasiya11/AnjaliChaurasiya11`, preserving the directories and existing unrelated files.
2. Commit and push the files, **including the hidden `.github/workflows/contribution-shooter.yml` directory**. If using GitHub's web upload, check the workflow file is present at that exact path.
3. The initial workflow should run when the workflow file or generator is pushed to main. Open the repository's **Actions** tab and enable workflows if prompted. Select **Refresh contribution space expedition**, choose the default branch, and click **Run workflow**. Check that the run succeeds.
4. The workflow uses the repository's automatic GitHub token (no personal access token is required), with contents: write permissions. If your repository or organization restricts Actions or writes, allow this workflow to write its generated assets.
5. The workflow is scheduled daily at 02:19 UTC (07:49 IST), subject to GitHub Actions availability. You can also run it manually. GitHub may disable scheduled workflows in inactive repositories.

Initial calendar: 28 December 2025–28 December 2026; 171 contributions on 15 active days, captured in the verified GitHub calendar snapshot.
Each station represents one calendar month in the rolling date range, including partial and zero-activity months. Monthly station coordinates are staggered with deterministic pseudo-random offsets. The craft docks at every station in chronological order, exits the visible panel, and follows a smooth closed return route to the initial station. Its cumulative contribution telemetry and the station counts are computed directly from the verified daily snapshot. The peak month is marked in amber.

The graphic uses a script-free animated SVG, suitable for embedding as an image in a README. It is a passive visualization, not a keyboard-controlled game. GitHub’s native contribution activity below the profile README cannot be customized or replaced. The workflow fetches actual calendar data via GitHub GraphQL, with public-calendar fallback; a failed fetch leaves the last successful committed SVG intact.
