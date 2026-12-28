# Contribution space shooter — setup

The contribution card tracks your actual rolling GitHub contribution calendar, not random data.

1. Extract this ZIP into the root of your existing profile repository, `AnjaliChaurasiya11/AnjaliChaurasiya11`, preserving the directories and existing unrelated files.
2. Commit and push the files, **including the hidden `.github/workflows/contribution-shooter.yml` directory**. If using GitHub's web upload, check the workflow file is present at that exact path.
3. The initial workflow should run when the workflow file or generator is pushed to main. Open the repository's **Actions** tab and enable workflows if prompted. Select **Refresh contribution space shooter**, choose the default branch, and click **Run workflow**. Check that the run succeeds.
4. The workflow uses the repository's automatic GitHub token (no personal access token is required), with contents: write permissions. If your repository or organization restricts Actions or writes, allow this workflow to write its generated assets.
5. The workflow is scheduled daily at 02:19 UTC (07:49 IST), subject to GitHub Actions availability. You can also run it manually. GitHub may disable scheduled workflows in inactive repositories.

Initial calendar: 28 December 2025–28 December 2026; 162 contributions on 15 active days, verified from the public profile.
The spaceship shoots real active-day squares. Once the calendar is dense, up to 18 representative active days become targets. The hit counter is the animation score, not the contribution count.

The graphic uses a script-free animated SVG, suitable for embedding as an image in a README. It is not a keyboard-controlled game. The workflow fetches actual calendar data via GitHub GraphQL, with public-calendar fallback; a failed fetch leaves the last successful committed SVG intact.
