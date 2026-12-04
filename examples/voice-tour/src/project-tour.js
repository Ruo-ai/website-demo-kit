// The first entry is the opening. The voice builder generates tracks for the following pages.
export const tourSteps = [
  { path: '/' },
  {
    path: '/overview',
    panels: [
      { voiceId: 'overview-intro', introduction: { stages: [{ topics: ['数据总量', '趋势图'] }] } },
      { id: 'trend', shots: [{ label: '查看趋势', text: '横轴表示日期，纵轴表示记录数量。峰值对应记录最多的一天。' }] },
    ],
  },
];

// Match the web tour's existing millisecond schedule for the introduction and detail shots.
export const wholePageHold = 1100;
const cameraTravel = 750;
const captionInterval = 40;
const introStageDuration = 8000;

export function scheduleTourPage(page, lengths = {}) {
  let cursor = 0;
  const scheduled = [];
  for (const panel of page.panels) {
    if (panel.introduction) {
      const start = cursor;
      const cues = [];
      panel.introduction.stages.forEach((stage, index) => {
        const stageStart = cursor;
        const partCount = 1 + stage.topics.length;
        const duration = Math.max(introStageDuration, (lengths[panel.voiceId]?.[index] || 0) + 350);
        for (let part = 0; part < partCount; part++) {
          const cueStart = cursor;
          cursor = stageStart + Math.round(duration * (part + 1) / partCount);
          cues.push({ stage: index, part, start: cueStart, end: cursor });
        }
      });
      scheduled.push({ panel, start, cues, end: cursor });
    } else {
      panel.shots.forEach((shot, index) => {
        const start = cursor + wholePageHold;
        const speak = start + cameraTravel;
        const readingTime = shot.text.length * captionInterval + Math.max(2100, shot.text.length * 65);
        const voiceLength = lengths[panel.id]?.[index] || 0;
        const pullBack = speak + Math.max(readingTime, voiceLength + 250);
        cursor = pullBack + cameraTravel;
        scheduled.push({ ...shot, panel, start, speak, pullBack, end: cursor });
      });
    }
  }
  return scheduled;
}
