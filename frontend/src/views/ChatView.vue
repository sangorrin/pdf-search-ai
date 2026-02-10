<script setup lang="ts">
import { ref, onMounted, nextTick } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { sendChatMessage } from '../api'

const route = useRoute()
const router = useRouter()

interface Message {
  role: 'user' | 'assistant'
  content: string
}

const pineconeId = ref(route.params.pineconeId as string)
const messages = ref<Message[]>([])
const userInput = ref('')
const isLoading = ref(false)
const errorMessage = ref('')
const messagesContainer = ref<HTMLElement | null>(null)

const scrollToBottom = () => {
  nextTick(() => {
    if (messagesContainer.value) {
      messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
    }
  })
}

const handleSendMessage = async () => {
  if (!userInput.value.trim() || isLoading.value) return

  const message = userInput.value.trim()
  userInput.value = ''
  errorMessage.value = ''

  // Add user message
  messages.value.push({
    role: 'user',
    content: message,
  })
  scrollToBottom()

  isLoading.value = true

  try {
    // Send to backend
    const response = await sendChatMessage(pineconeId.value, message)

    // Add assistant response
    messages.value.push({
      role: 'assistant',
      content: response.response,
    })
    scrollToBottom()
  } catch (error: any) {
    errorMessage.value =
      error.response?.data?.detail || 'Failed to get response'
    // Remove user message on error
    messages.value.pop()
  } finally {
    isLoading.value = false
  }
}

const handleKeyPress = (e: KeyboardEvent) => {
  if (e.key === 'Enter' && !e.shiftKey) {
    e.preventDefault()
    handleSendMessage()
  }
}

const goBack = () => {
  router.push('/')
}

onMounted(() => {
  // Add welcome message
  messages.value.push({
    role: 'assistant',
    content:
      "Hello! I'm ready to answer questions about your PDF. What would you like to know?",
  })
})
</script>

<template>
  <div class="min-h-screen flex flex-col">
    <!-- Header -->
    <header class="bg-white shadow-sm border-b border-gray-200">
      <div class="max-w-5xl mx-auto px-4 py-4 flex items-center justify-between">
        <div class="flex items-center space-x-4">
          <button
            @click="goBack"
            class="text-gray-600 hover:text-gray-900 transition-colors"
          >
            <svg
              class="w-6 h-6"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                stroke-linecap="round"
                stroke-linejoin="round"
                stroke-width="2"
                d="M10 19l-7-7m0 0l7-7m-7 7h18"
              />
            </svg>
          </button>
          <div>
            <h1 class="text-xl font-bold text-gray-900">PDF Chat</h1>
            <p class="text-sm text-gray-500">Powered by GPT-5</p>
          </div>
        </div>
        <div class="text-xs text-gray-500 font-mono">
          {{ pineconeId }}
        </div>
      </div>
    </header>

    <!-- Messages Container -->
    <div
      ref="messagesContainer"
      class="flex-1 overflow-y-auto bg-gradient-to-b from-gray-50 to-white"
    >
      <div class="max-w-4xl mx-auto px-4 py-8 space-y-6">
        <div
          v-for="(message, index) in messages"
          :key="index"
          class="flex"
          :class="{
            'justify-end': message.role === 'user',
            'justify-start': message.role === 'assistant',
          }"
        >
          <div
            class="max-w-3xl rounded-2xl px-6 py-4 shadow-sm"
            :class="{
              'bg-indigo-600 text-white': message.role === 'user',
              'bg-white text-gray-900 border border-gray-200':
                message.role === 'assistant',
            }"
          >
            <div class="flex items-start space-x-3">
              <div
                v-if="message.role === 'assistant'"
                class="flex-shrink-0 w-8 h-8 rounded-full bg-indigo-100 flex items-center justify-center"
              >
                <svg
                  class="w-5 h-5 text-indigo-600"
                  fill="none"
                  stroke="currentColor"
                  viewBox="0 0 24 24"
                >
                  <path
                    stroke-linecap="round"
                    stroke-linejoin="round"
                    stroke-width="2"
                    d="M9.663 17h4.673M12 3v1m6.364 1.636l-.707.707M21 12h-1M4 12H3m3.343-5.657l-.707-.707m2.828 9.9a5 5 0 117.072 0l-.548.547A3.374 3.374 0 0014 18.469V19a2 2 0 11-4 0v-.531c0-.895-.356-1.754-.988-2.386l-.548-.547z"
                  />
                </svg>
              </div>
              <div class="flex-1 whitespace-pre-wrap">{{ message.content }}</div>
            </div>
          </div>
        </div>

        <!-- Loading Indicator -->
        <div v-if="isLoading" class="flex justify-start">
          <div
            class="bg-white border border-gray-200 rounded-2xl px-6 py-4 shadow-sm"
          >
            <div class="flex items-center space-x-2">
              <div
                class="w-2 h-2 bg-gray-400 rounded-full animate-bounce"
                style="animation-delay: 0ms"
              ></div>
              <div
                class="w-2 h-2 bg-gray-400 rounded-full animate-bounce"
                style="animation-delay: 150ms"
              ></div>
              <div
                class="w-2 h-2 bg-gray-400 rounded-full animate-bounce"
                style="animation-delay: 300ms"
              ></div>
            </div>
          </div>
        </div>

        <!-- Error Message -->
        <div v-if="errorMessage" class="flex justify-center">
          <div class="bg-red-50 border border-red-200 rounded-lg px-4 py-3">
            <p class="text-red-700 text-sm">{{ errorMessage }}</p>
          </div>
        </div>
      </div>
    </div>

    <!-- Input Area -->
    <div class="bg-white border-t border-gray-200 shadow-lg">
      <div class="max-w-4xl mx-auto px-4 py-4">
        <div class="flex items-end space-x-4">
          <div class="flex-1">
            <textarea
              v-model="userInput"
              @keypress="handleKeyPress"
              placeholder="Ask a question about your PDF..."
              rows="1"
              class="w-full px-4 py-3 border border-gray-300 rounded-xl focus:outline-none focus:ring-2 focus:ring-indigo-500 focus:border-transparent resize-none"
              :disabled="isLoading"
            ></textarea>
          </div>
          <button
            @click="handleSendMessage"
            :disabled="!userInput.trim() || isLoading"
            class="px-6 py-3 bg-indigo-600 text-white rounded-xl hover:bg-indigo-700 disabled:bg-gray-300 disabled:cursor-not-allowed transition-colors font-medium shadow-sm"
          >
            <svg
              class="w-5 h-5"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                stroke-linecap="round"
                stroke-linejoin="round"
                stroke-width="2"
                d="M12 19l9 2-9-18-9 18 9-2zm0 0v-8"
              />
            </svg>
          </button>
        </div>
        <p class="text-xs text-gray-500 mt-2 text-center">
          Press Enter to send, Shift+Enter for new line
        </p>
      </div>
    </div>
  </div>
</template>

<style scoped>
@keyframes bounce {
  0%,
  100% {
    transform: translateY(0);
  }
  50% {
    transform: translateY(-0.5rem);
  }
}

.animate-bounce {
  animation: bounce 1s infinite;
}
</style>
