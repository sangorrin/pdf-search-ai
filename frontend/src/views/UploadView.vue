<script setup lang="ts">
import { ref, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { uploadPDF, getJobStatus, listPDFs, type PDFInfo } from '../api'

const router = useRouter()

const isDragging = ref(false)
const isUploading = ref(false)
const uploadProgress = ref('')
const errorMessage = ref('')
const existingPDFs = ref<PDFInfo[]>([])
const searchQuery = ref('')
const isLoadingPDFs = ref(false)

const loadExistingPDFs = async () => {
  isLoadingPDFs.value = true
  try {
    existingPDFs.value = await listPDFs()
  } catch (error) {
    console.error('Failed to load existing PDFs:', error)
  } finally {
    isLoadingPDFs.value = false
  }
}

const filteredPDFs = () => {
  if (!searchQuery.value) return existingPDFs.value
  return existingPDFs.value.filter(pdf =>
    pdf.name.toLowerCase().includes(searchQuery.value.toLowerCase())
  )
}

const selectExistingPDF = (pdf: PDFInfo) => {
  router.push(`/chat/${pdf.pinecone_id}?name=${encodeURIComponent(pdf.name)}`)
}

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
            router.push(`/chat/${status.pinecone_id}?name=${encodeURIComponent(status.pdf_name || file.name)}`)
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

onMounted(() => {
  loadExistingPDFs()
})
</script>

<template>
  <div class="min-h-screen bg-gray-50">
    <!-- Header -->
    <div class="bg-white border-b border-gray-200">
      <div class="max-w-6xl mx-auto px-4 py-6">
        <h1 class="text-3xl font-bold text-gray-900">Search PDFs with AI</h1>
        <p class="text-gray-600 mt-1">Upload or select a PDF to start asking questions</p>
      </div>
    </div>

    <!-- Main Content -->
    <div class="max-w-6xl mx-auto px-4 py-8">
      <div class="grid grid-cols-1 lg:grid-cols-2 gap-6">

        <!-- Upload Section -->
        <div class="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
          <h2 class="text-xl font-semibold text-gray-900 mb-4">📤 Upload New PDF</h2>

          <div
            @dragover="handleDragOver"
            @dragleave="handleDragLeave"
            @drop="handleDrop"
            class="border-2 border-dashed rounded-lg p-12 text-center transition-colors cursor-pointer"
            :class="{
              'border-blue-400 bg-blue-50': isDragging,
              'border-gray-300 hover:border-gray-400 hover:bg-gray-50': !isDragging && !isUploading,
              'border-green-400 bg-green-50': isUploading,
            }"
          >
            <div v-if="!isUploading">
              <div class="text-4xl mb-3">📄</div>
              <div class="mb-2">
                <label for="file-upload" class="cursor-pointer text-blue-600 hover:text-blue-700 font-medium">
                  Click to upload
                  <input
                    id="file-upload"
                    type="file"
                    accept=".pdf"
                    class="sr-only"
                    @change="handleFileSelect"
                  />
                </label>
                <span class="text-gray-600"> or drag and drop</span>
              </div>
              <p class="text-sm text-gray-500">PDF files only</p>
            </div>
            <div v-else class="py-4">
              <div class="text-4xl mb-3 animate-pulse">⏳</div>
              <p class="text-gray-700 font-medium">{{ uploadProgress }}</p>
            </div>
          </div>

          <div v-if="errorMessage" class="mt-4 p-3 bg-red-50 border border-red-200 rounded-lg text-sm text-red-700">
            ❌ {{ errorMessage }}
          </div>
        </div>

        <!-- Existing PDFs Section -->
        <div class="bg-white rounded-lg shadow-sm border border-gray-200 p-6">
          <h2 class="text-xl font-semibold text-gray-900 mb-4">📚 Your PDFs</h2>

          <div class="mb-4">
            <input
              v-model="searchQuery"
              type="text"
              placeholder="🔍 Search PDFs..."
              class="w-full px-4 py-2 border border-gray-300 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 focus:border-transparent"
            />
          </div>

          <div class="border border-gray-200 rounded-lg overflow-hidden max-h-96 overflow-y-auto">
            <div v-if="isLoadingPDFs" class="p-8 text-center text-gray-500">
              <div class="text-3xl mb-2">⏳</div>
              <p>Loading PDFs...</p>
            </div>

            <div v-else-if="existingPDFs.length === 0" class="p-8 text-center text-gray-500">
              <div class="text-4xl mb-2">📂</div>
              <p class="font-medium">No PDFs yet</p>
              <p class="text-sm">Upload your first PDF to get started</p>
            </div>

            <div v-else-if="filteredPDFs().length === 0" class="p-8 text-center text-gray-500">
              <div class="text-4xl mb-2">🔍</div>
              <p>No PDFs match your search</p>
            </div>

            <div v-else class="divide-y divide-gray-200">
              <button
                v-for="pdf in filteredPDFs()"
                :key="pdf.pinecone_id"
                @click="selectExistingPDF(pdf)"
                class="w-full px-4 py-3 hover:bg-gray-50 transition-colors text-left flex items-center justify-between group"
              >
                <div class="flex items-center space-x-3 flex-1 min-w-0">
                  <div class="text-2xl flex-shrink-0">📄</div>
                  <div class="flex-1 min-w-0">
                    <p class="font-medium text-gray-900 truncate">{{ pdf.name }}</p>
                    <p class="text-xs text-gray-500 truncate">{{ pdf.pinecone_id }}</p>
                  </div>
                </div>
                <div class="text-blue-600 opacity-0 group-hover:opacity-100 transition-opacity flex-shrink-0">→</div>
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
