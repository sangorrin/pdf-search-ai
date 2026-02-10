<script setup lang="ts">
import { ref } from 'vue'
import { useRouter } from 'vue-router'
import { uploadPDF, getJobStatus } from '../api'

const router = useRouter()

const isDragging = ref(false)
const isUploading = ref(false)
const uploadProgress = ref('')
const errorMessage = ref('')

const handleDragOver = (e: DragEvent) => {
  e.preventDefault()
  isDragging.value = true
}

const handleDragLeave = () => {
  isDragging.value = false
}

const handleDrop = async (e: DragEvent) => {
  e.preventDefault()
  isDragging.value = false

  const files = e.dataTransfer?.files
  if (files && files.length > 0) {
    await handleFileUpload(files[0])
  }
}

const handleFileSelect = async (e: Event) => {
  const target = e.target as HTMLInputElement
  const files = target.files
  if (files && files.length > 0) {
    await handleFileUpload(files[0])
  }
}

const handleFileUpload = async (file: File) => {
  if (!file.name.endsWith('.pdf')) {
    errorMessage.value = 'Please upload a PDF file'
    return
  }

  errorMessage.value = ''
  isUploading.value = true
  uploadProgress.value = 'Uploading PDF...'

  try {
    // Upload file and get job ID
    const { job_id } = await uploadPDF(file)
    uploadProgress.value = 'Processing PDF...'

    // Poll for job completion
    const pollInterval = setInterval(async () => {
      try {
        const status = await getJobStatus(job_id)

        if (status.status === 'completed' && status.pinecone_id) {
          clearInterval(pollInterval)
          uploadProgress.value = 'Complete! Redirecting...'
          setTimeout(() => {
            router.push(`/chat/${status.pinecone_id}`)
          }, 500)
        } else if (status.status === 'failed') {
          clearInterval(pollInterval)
          errorMessage.value = status.error || 'Failed to process PDF'
          isUploading.value = false
          uploadProgress.value = ''
        }
      } catch (error) {
        clearInterval(pollInterval)
        errorMessage.value = 'Error checking job status'
        isUploading.value = false
        uploadProgress.value = ''
      }
    }, 2000)
  } catch (error: any) {
    errorMessage.value = error.response?.data?.detail || 'Failed to upload PDF'
    isUploading.value = false
    uploadProgress.value = ''
  }
}
</script>

<template>
  <div class="min-h-screen flex items-center justify-center p-4">
    <div class="max-w-2xl w-full">
      <!-- Header -->
      <div class="text-center mb-12">
        <h1 class="text-5xl font-bold text-gray-900 mb-4">
          Search PDFs with AI
        </h1>
        <p class="text-xl text-gray-600">
          Upload a PDF datasheet and ask questions in natural language
        </p>
      </div>

      <!-- Upload Area -->
      <div
        class="bg-white rounded-2xl shadow-xl p-8 transition-all duration-200"
        :class="{ 'ring-4 ring-indigo-500 ring-opacity-50': isDragging }"
      >
        <div
          @dragover="handleDragOver"
          @dragleave="handleDragLeave"
          @drop="handleDrop"
          class="border-3 border-dashed border-gray-300 rounded-xl p-12 text-center transition-colors duration-200"
          :class="{
            'border-indigo-500 bg-indigo-50': isDragging,
            'hover:border-gray-400': !isUploading,
          }"
        >
          <div v-if="!isUploading">
            <svg
              class="mx-auto h-16 w-16 text-gray-400 mb-4"
              stroke="currentColor"
              fill="none"
              viewBox="0 0 48 48"
              aria-hidden="true"
            >
              <path
                d="M28 8H12a4 4 0 00-4 4v20m32-12v8m0 0v8a4 4 0 01-4 4H12a4 4 0 01-4-4v-4m32-4l-3.172-3.172a4 4 0 00-5.656 0L28 28M8 32l9.172-9.172a4 4 0 015.656 0L28 28m0 0l4 4m4-24h8m-4-4v8m-12 4h.02"
                stroke-width="2"
                stroke-linecap="round"
                stroke-linejoin="round"
              />
            </svg>
            <div class="text-lg text-gray-700 mb-2">
              <label
                for="file-upload"
                class="relative cursor-pointer rounded-md font-semibold text-indigo-600 hover:text-indigo-500"
              >
                <span>Upload a PDF</span>
                <input
                  id="file-upload"
                  name="file-upload"
                  type="file"
                  accept=".pdf"
                  class="sr-only"
                  @change="handleFileSelect"
                />
              </label>
              <span class="text-gray-500"> or drag and drop</span>
            </div>
            <p class="text-sm text-gray-500">PDF files only</p>
          </div>

          <div v-else class="py-4">
            <div class="inline-block animate-spin rounded-full h-12 w-12 border-b-2 border-indigo-600 mb-4"></div>
            <p class="text-lg text-gray-700 font-medium">{{ uploadProgress }}</p>
          </div>
        </div>

        <!-- Error Message -->
        <div
          v-if="errorMessage"
          class="mt-6 p-4 bg-red-50 border border-red-200 rounded-lg"
        >
          <p class="text-red-700">{{ errorMessage }}</p>
        </div>
      </div>

      <!-- Info Section -->
      <div class="mt-8 text-center text-gray-600">
        <p class="text-sm">
          Your PDF will be processed and indexed for semantic search.
          <br />
          Once complete, you'll be able to ask questions about its content.
        </p>
      </div>
    </div>
  </div>
</template>
