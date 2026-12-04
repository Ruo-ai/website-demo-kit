export const stageVoice = {
  overview: ['欢迎查看项目概览。先看数据总量，再展开趋势图。'],
};

export function detailVoice(panel, index) {
  return panel.shots[index].text;
}
