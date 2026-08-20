export default defineAppConfig({
  pages: [
    'pages/index/index',
    'pages/quiz/index',
    'pages/report/index',
    'pages/profile/index',
    'pages/knowledge/index',
    'pages/wrong-book/index',
    'pages/speak/index',
    'pages/pk/index',
    'pages/leaderboard/index',
    'pages/vip/index',
    'pages/placement/index',
  ],
  networkTimeout: {
    request: 600000,
    connectSocket: 600000,
    uploadFile: 600000,
    downloadFile: 600000,
  },
  window: {
    backgroundTextStyle: 'light',
    navigationBarBackgroundColor: '#f4faf5',
    navigationBarTitleText: 'AI英语闯关',
    navigationBarTextStyle: 'black',
  },
  tabBar: {
    color: '#6b8473',
    selectedColor: '#3f8f50',
    backgroundColor: '#f4faf5',
    borderStyle: 'white',
    list: [
      {
        pagePath: 'pages/index/index',
        text: '闯关',
        iconPath: 'assets/tab-home.png',
        selectedIconPath: 'assets/tab-home-active.png',
      },
      {
        pagePath: 'pages/profile/index',
        text: '我的',
        iconPath: 'assets/tab-me.png',
        selectedIconPath: 'assets/tab-me-active.png',
      },
    ],
  },
  permission: {
    'scope.writePhotosAlbum': {
      desc: '用于保存学习海报到相册',
    },
  },
})
