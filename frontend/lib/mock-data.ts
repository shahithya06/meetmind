export type TranscriptLine = { time: string; speaker: string; text: string };
export type Decision = { title: string; detail: string; time: string };
export type TaskStatus = "Pending" | "In Progress" | "Completed";
export type ActionItem = { id: string; task: string; owner: string; initials: string; due: string | null; meetingId: string; status: TaskStatus };
export type Meeting = {
  id: string; title: string; date: string; time: string; duration: string; participants: string[]; category: string;
  summary: string; discussion: string[]; decisions: Decision[]; transcript: TranscriptLine[]; status: "Analysed" | "Processing" | "Processed" | "Failed";
};

export const meetings: Meeting[] = [
  {
    id: "product-roadmap-q3", title: "Product roadmap · Q3 planning", date: "2026-12-09", time: "10:00 AM", duration: "48 min", participants: ["Olivia Chen", "Marcus Reed", "Priya Shah", "Daniel Kim"], category: "Product",
    summary: "The team aligned on a focused Q3 roadmap, prioritising onboarding improvements and the analytics beta. The mobile redesign moves to the next planning cycle while the team validates enterprise demand.",
    discussion: ["Activation is the clearest near-term opportunity for improving retention.", "Enterprise customers need more flexible workspace permissions.", "The analytics beta should launch to a small customer cohort first."],
    decisions: [
      { title: "Prioritise onboarding improvements for Q3", detail: "The team will focus the first sprint on reducing setup friction for new workspaces.", time: "00:18:42" },
      { title: "Launch analytics beta with 10 design partners", detail: "A small cohort will validate reporting workflows before a wider release.", time: "00:32:16" },
      { title: "Move mobile redesign to the next planning cycle", detail: "Mobile work is deferred until the enterprise needs assessment is complete.", time: "00:41:08" },
    ],
    transcript: [
      { time: "00:00:12", speaker: "Olivia Chen", text: "Thanks, everyone. The goal today is to leave with a realistic Q3 plan. We have a lot of good ideas, so let's anchor on the work that will move activation and retention." },
      { time: "00:04:36", speaker: "Marcus Reed", text: "Looking at the funnel, setup completion is where we see the biggest drop. Teams are getting stuck before they invite anyone else into the workspace." },
      { time: "00:08:51", speaker: "Priya Shah", text: "That lines up with what we hear from new accounts. The permissions model is also hard to understand when an admin is setting up a larger team." },
      { time: "00:14:20", speaker: "Daniel Kim", text: "We can simplify the first-run flow and make the role choices clearer. I would keep the first pass tightly scoped so we can measure the effect." },
      { time: "00:18:42", speaker: "Olivia Chen", text: "Let's make onboarding improvements the first Q3 priority. We can review the updated flow with customer success before it ships." },
      { time: "00:24:05", speaker: "Marcus Reed", text: "For analytics, I suggest we start with a small group of customers. Ten design partners should give us enough feedback without overloading the team." },
      { time: "00:32:16", speaker: "Priya Shah", text: "Agreed. We'll launch the analytics beta with ten design partners and use their feedback to decide what belongs in the general release." },
      { time: "00:41:08", speaker: "Olivia Chen", text: "The mobile redesign can wait for the next planning cycle. Let's first finish the enterprise needs assessment and bring that back with evidence." },
    ], status: "Analysed",
  },
  {
    id: "design-critique-onboarding", title: "Design critique · New onboarding", date: "2026-12-08", time: "2:30 PM", duration: "36 min", participants: ["Priya Shah", "Sofia Martinez", "Ethan Cole"], category: "Design",
    summary: "Design reviewed the new onboarding flow and agreed to test clearer progress cues and a shorter workspace setup sequence with first-time users.",
    discussion: ["Progress indicators should explain what remains, not just show a percentage.", "The invitation step needs to be optional during initial setup.", "Empty states should include a concrete first action."],
    decisions: [{ title: "Test an optional team invitation step", detail: "New users can finish setup before inviting teammates.", time: "00:25:12" }],
    transcript: [
      { time: "00:01:04", speaker: "Priya Shah", text: "I'd like us to look at the first three screens as one experience. The current progress bar doesn't tell people what they still need to do." },
      { time: "00:09:18", speaker: "Sofia Martinez", text: "We can make each step explicit and let people know why we ask for each detail. The invite screen is where several users pause." },
      { time: "00:17:40", speaker: "Ethan Cole", text: "Could we let them finish the workspace first and invite the rest of the team later? That would make the first session feel smaller." },
      { time: "00:25:12", speaker: "Priya Shah", text: "Yes, let's test making invitations optional during setup. We should compare completion and invitation rates in the usability round." },
    ], status: "Analysed",
  },
  {
    id: "weekly-growth-review", title: "Weekly growth review", date: "2026-12-05", time: "11:00 AM", duration: "52 min", participants: ["Marcus Reed", "Ava Wilson", "Noah Patel", "Olivia Chen"], category: "Growth",
    summary: "The growth team reviewed acquisition performance and agreed to shift the next experiment toward improving qualified trial conversion.",
    discussion: ["Organic sign-ups grew week over week, while paid conversion stayed flat.", "The pricing page is a high-intent point in the trial journey.", "Sales feedback suggests setup time is a common blocker."],
    decisions: [{ title: "Run a pricing page messaging experiment", detail: "The team will test clearer plan comparisons for trial visitors.", time: "00:36:48" }],
    transcript: [
      { time: "00:02:10", speaker: "Marcus Reed", text: "Organic sign-ups are up again, but paid conversion has been mostly flat for three weeks. We should look at where qualified teams are hesitating." },
      { time: "00:16:32", speaker: "Ava Wilson", text: "Sales has heard that people understand the value but aren't sure which plan fits their team. The comparison table could be doing more work." },
      { time: "00:36:48", speaker: "Olivia Chen", text: "Let's run a pricing page messaging experiment. We can make the plan differences clearer and measure qualified trial conversion." },
    ], status: "Analysed",
  },
  {
    id: "customer-advisory-board", title: "Customer advisory board", date: "2026-12-03", time: "9:30 AM", duration: "1 hr 12 min", participants: ["Olivia Chen", "Liam Turner", "Mia Brooks", "Priya Shah", "Grace Lee", "Samir Patel"], category: "Customer",
    summary: "Advisory customers shared feedback on reporting, collaboration and workspace administration. Reporting exports and role clarity emerged as recurring needs.",
    discussion: ["Finance teams need exports that can be scheduled and shared.", "Admins want a clear audit of workspace role changes.", "Cross-functional teams share reports outside the product today."],
    decisions: [{ title: "Explore scheduled report exports", detail: "Product will validate export workflows with advisory customers.", time: "00:54:22" }],
    transcript: [
      { time: "00:03:15", speaker: "Liam Turner", text: "Our finance team needs to export the weekly view and share it with people who don't work in the product every day." },
      { time: "00:21:06", speaker: "Mia Brooks", text: "I also need to understand who changed a role and when. We have to be confident that access is being managed consistently." },
      { time: "00:54:22", speaker: "Olivia Chen", text: "We'll explore scheduled report exports and bring a few workflow options back to this group." },
    ], status: "Analysed",
  },
  {
    id: "engineering-sprint-review", title: "Engineering sprint review", date: "2026-12-01", time: "3:00 PM", duration: "42 min", participants: ["Daniel Kim", "Ethan Cole", "Noah Patel", "Marcus Reed", "Grace Lee"], category: "Engineering",
    summary: "Engineering reviewed the latest sprint, including performance work and reliability improvements. The team will keep the staged rollout and monitor API latency.",
    discussion: ["The new caching layer reduced median response time in staging.", "A staged rollout provides a clearer rollback path.", "The team needs a shared view of service-level indicators."],
    decisions: [{ title: "Use a staged rollout for the caching change", detail: "The change will be released to a small percentage of traffic first.", time: "00:28:39" }],
    transcript: [
      { time: "00:05:28", speaker: "Daniel Kim", text: "The cache change is looking good in staging. Median response time is down, though we still need to watch the slower queries." },
      { time: "00:28:39", speaker: "Ethan Cole", text: "Let's use a staged rollout so we can compare the indicators before moving all traffic over." },
    ], status: "Analysed",
  },
];

export const actionItems: ActionItem[] = [
  { id: "a1", task: "Share the updated onboarding flow with Customer Success", owner: "Priya Shah", initials: "PS", due: "2026-12-12", meetingId: "product-roadmap-q3", status: "In Progress" },
  { id: "a2", task: "Recruit ten design partners for the analytics beta", owner: "Marcus Reed", initials: "MR", due: "2026-12-16", meetingId: "product-roadmap-q3", status: "Pending" },
  { id: "a3", task: "Prepare the optional invitation flow prototype", owner: "Sofia Martinez", initials: "SM", due: "2026-12-11", meetingId: "design-critique-onboarding", status: "In Progress" },
  { id: "a4", task: "Draft pricing page messaging variants", owner: "Ava Wilson", initials: "AW", due: "2026-12-15", meetingId: "weekly-growth-review", status: "Pending" },
  { id: "a5", task: "Document enterprise role and permission needs", owner: "Olivia Chen", initials: "OC", due: null, meetingId: "customer-advisory-board", status: "Pending" },
  { id: "a6", task: "Review staged rollout service indicators", owner: "Daniel Kim", initials: "DK", due: "2026-12-08", meetingId: "engineering-sprint-review", status: "Completed" },
];

export const activity = [
  { week: "Oct 27", meetings: 4 }, { week: "Nov 3", meetings: 6 }, { week: "Nov 10", meetings: 5 },
  { week: "Nov 17", meetings: 8 }, { week: "Nov 24", meetings: 7 }, { week: "Dec 1", meetings: 9 },
];

export function meetingFor(id: string): Meeting | undefined { return meetings.find((meeting) => meeting.id === id); }
export function meetingTitle(id: string): string { return meetingFor(id)?.title ?? "Unknown meeting"; }
