<script setup lang="ts">
import { ref, onMounted, nextTick, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { sendChatMessage } from '../api'

const route = useRoute()
const router = useRouter()

interface Message {
  role: 'user' | 'assistant'
  content: string
}

const pineconeId = ref(route.params.pineconeId as string)
const pdfName = ref(route.query.name as string || pineconeId.value)
const messages = ref<Message[]>([])
const userInput = ref('')
const isLoading = ref(false)
const errorMessage = ref('')
const messagesContainer = ref<HTMLElement | null>(null)
const textarea = ref<HTMLTextAreaElement | null>(null)

const scrollToBottom = () => {
  nextTick(() => {
    if (messagesContainer.value) {
      messagesContainer.value.scrollTop = messagesContainer.value.scrollHeight
    }
  })
}

const adjustTextareaHeight = () => {
  if (textarea.value) {
    textarea.value.style.height = 'auto'
    textarea.value.style.height = Math.min(textarea.value.scrollHeight, 200) + 'px'
  }
}

watch(userInput, () => {
  adjustTextareaHeight()
})

const handleSendMessage = async () => {
  if (!userInput.value.trim() || isLoading.value) return

  const message = userInput.value.trim()
  userInput.value = ''
  errorMessage.value = ''
  adjustTextareaHeight()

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
  adjustTextareaHeight()
})
</script>

<template>
  <div class="min-h-screen flex flex-col bg-gray-50">
    <!-- Header -->
    <header class="bg-white shadow-sm border-b border-gray-200 sticky top-0 z-10">
      <div class="max-w-4xl mx-auto px-4 py-4 flex items-center justify-between">
        <button
          @click="goBack"
          class="flex items-center space-x-2 text-blue-600 hover:text-blue-700 transition-colors font-medium px-3 py-2 rounded-lg hover:bg-blue-50"
        >
          <span class="text-xl">←</span>
          <span>Back to PDFs</span>
        </button>
        <div class="flex items-center space-x-3">
          <div class="text-right">
            <h1 class="text-lg font-bold text-gray-900 truncate max-w-xs">
              {{ pdfName }}
            </h1>
            <p class="text-xs text-gray-500">GPT-5 • Pinecone</p>
          </div>
          <div class="text-3xl">📄</div>
        </div>
      </div>
    </header>

    <!-- Messages Container -->
    <div ref="messagesContainer" class="flex-1 overflow-y-auto">
      <div class="max-w-4xl mx-auto px-4 py-8 space-y-4">
        <div
          v-for="(message, index) in messages"
          :key="index"
          class="flex items-start space-x-3"
        >
          <!-- Avatar -->
          <div class="flex-shrink-0 text-2xl">
            {{ message.role === 'user' ? '👤' : '🤖' }}
          </div>

          <!-- Message Content -->
          <div class="flex-1">
            <div class="text-xs text-gray-500 mb-1 font-medium">
              {{ message.role === 'user' ? 'You' : 'AI Assistant' }}
            </div>
            <div
              class="rounded-lg px-4 py-3 max-w-3xl"
              :class="{
                'bg-blue-600 text-white': message.role === 'user',
                'bg-white text-gray-900 border border-gray-200': message.role === 'assistant',
              }"
            >
              <div class="whitespace-pre-wrap break-words text-sm">{{ message.content }}</div>
            </div>
          </div>
        </div>

        <!-- Loading Indicator -->
        <div v-if="isLoading" class="flex items-start space-x-3">
          <div class="flex-shrink-0 text-2xl">🤖</div>
          <div class="flex-1">
            <div class="text-xs text-gray-500 mb-1 font-medium">AI Assistant</div>
            <div class="bg-white border border-gray-200 rounded-lg px-4 py-3">
              <div class="flex items-center space-x-2 text-gray-400">
                <span class="animate-pulse">●</span>
                <span class="animate-pulse" style="animation-delay: 150ms">●</span>
                <span class="animate-pulse" style="animation-delay: 300ms">●</span>
              </div>
            </div>
          </div>
        </div>

        <!-- Error Message -->
        <div v-if="errorMessage" class="flex justify-center">
          <div class="bg-red-50 border border-red-200 rounded-lg px-4 py-3 max-w-2xl text-sm text-red-700">
            ❌ {{ errorMessage }}
          </div>
        </div>
      </div>
    </div>

    <!-- Input Area -->
    <div class="bg-white border-t border-gray-200 shadow-lg sticky bottom-0">
      <div class="max-w-4xl mx-auto px-4 py-4">
        <div class="flex items-end space-x-3">
          <textarea
            ref="textarea"
            v-model="userInput"
            placeholder="Ask a question about your PDF..."
            rows="1"
            class="flex-1 px-4 py-3 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent resize-none overflow-y-auto max-h-48"
            :disabled="isLoading"
            @keydown.enter.exact.prevent="handleSendMessage"
          ></textarea>
          <button
            @click="handleSendMessage"
            :disabled="!userInput.trim() || isLoading"
            class="flex-shrink-0 px-6 py-3 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:bg-gray-300 disabled:cursor-not-allowed transition-colors font-medium"
          >
            Send
          </button>
        </div>
        <p class="text-xs text-gray-500 mt-2 text-center">
          Press Enter to send • Shift+Enter for new line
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
