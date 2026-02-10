import { createRouter, createWebHistory } from 'vue-router'
import UploadView from './views/UploadView.vue'
import ChatView from './views/ChatView.vue'

const router = createRouter({
  history: createWebHistory(),
  routes: [
    {
      path: '/',
      name: 'upload',
      component: UploadView,
    },
    {
      path: '/chat/:pineconeId',
      name: 'chat',
      component: ChatView,
    },
  ],
})

export default router
