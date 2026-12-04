<template>
  <Dialog
    v-model:visible="visible"
    header="Генератор надежных паролей"
    :modal="true"
    :style="{ width: '440px' }"
  >
    <div class="flex flex-col gap-4 py-2">
      <!-- Generated Password Box -->
      <div class="relative flex items-center bg-slate-100 dark:bg-slate-900 p-3 rounded-lg border border-slate-300 dark:border-slate-700">
        <input
          type="text"
          readonly
          :value="password"
          class="w-full bg-transparent font-mono text-lg font-semibold text-slate-800 dark:text-slate-100 outline-none pr-10 cursor-pointer select-all"
          @click="$event.target.select()"
          title="Нажмите, чтобы выделить"
        />
        <Button
          :icon="isCopied ? 'pi pi-check' : 'pi pi-copy'"
          text
          rounded
          :class="['!absolute right-2 transition-colors', isCopied ? '!text-green-600 dark:!text-green-400' : '']"
          @click="copyPassword"
          :title="isCopied ? 'Скопировано!' : 'Скопировать пароль'"
        />
      </div>

      <!-- Length Slider -->
      <div>
        <div class="flex justify-between items-center mb-1 text-sm font-medium text-slate-700 dark:text-slate-300">
          <span>Длина пароля:</span>
          <span class="font-mono text-blue-600 dark:text-blue-400 font-bold">{{ length }}</span>
        </div>
        <Slider v-model="length" :min="6" :max="32" class="w-full" @change="generate" />
      </div>

      <!-- Character Options -->
      <div class="grid grid-cols-2 gap-2 text-sm text-slate-700 dark:text-slate-300">
        <label class="flex items-center gap-2 cursor-pointer">
          <Checkbox v-model="useUpper" :binary="true" @change="generate" />
          <span>Заглавные (A-Z)</span>
        </label>
        <label class="flex items-center gap-2 cursor-pointer">
          <Checkbox v-model="useLower" :binary="true" @change="generate" />
          <span>Строчные (a-z)</span>
        </label>
        <label class="flex items-center gap-2 cursor-pointer">
          <Checkbox v-model="useDigits" :binary="true" @change="generate" />
          <span>Цифры (0-9)</span>
        </label>
        <label class="flex items-center gap-2 cursor-pointer">
          <Checkbox v-model="useSymbols" :binary="true" @change="generate" />
          <span>Спецсимволы (@ - _ .)</span>
        </label>
      </div>

      <p v-if="useSymbols" class="text-[11px] text-slate-500 dark:text-slate-400 m-0 flex items-start gap-1.5 leading-snug">
        <i class="pi pi-shield text-[11px] text-emerald-600 dark:text-emerald-400 mt-0.5 shrink-0"></i>
        <span>Используются только безопасные спецсимволы (<span class="font-mono">@ - _ .</span>), которые не требуют экранирования в ссылках, ClearBat, командной строке и BackOffice.</span>
      </p>
    </div>

    <template #footer>
      <div class="grid grid-cols-2 gap-2.5 w-full pt-2">
        <Button
          label="Обновить"
          icon="pi pi-refresh"
          severity="secondary"
          outlined
          size="small"
          class="w-full justify-center"
          @click="generate"
          title="Сгенерировать другой пароль"
        />

        <Button
          v-if="canSelect"
          label="Использовать пароль"
          icon="pi pi-check"
          severity="primary"
          size="small"
          class="w-full justify-center"
          @click="usePassword"
        />

        <Button
          v-else
          label="Скопировать и закрыть"
          icon="pi pi-check"
          severity="primary"
          size="small"
          class="w-full justify-center"
          @click="copyAndClose"
        />
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { ref, watch } from 'vue'
import Dialog from 'primevue/dialog'
import Button from 'primevue/button'
import Slider from 'primevue/slider'
import Checkbox from 'primevue/checkbox'
import { useToast } from 'primevue/usetoast'
import { toolsApi } from '../api/tools'

const props = defineProps({
  modelValue: Boolean,
  canSelect: {
    type: Boolean,
    default: false,
  },
})
const emit = defineEmits(['update:modelValue', 'selected'])

const visible = ref(props.modelValue)
watch(() => props.modelValue, (val) => {
  visible.value = val
  if (val) generate()
})
watch(visible, (val) => emit('update:modelValue', val))

const length = ref(12)
const useUpper = ref(true)
const useLower = ref(true)
const useDigits = ref(true)
const useSymbols = ref(true)
const password = ref('')
const isCopied = ref(false)
const toast = useToast()

// Safe special symbols that never need escaping in URLs, ClearBat, Windows CMD/bat, PowerShell/Bash, XML, or SendKeys
const SAFE_SYMBOLS = '@-_.'

const randomIndex = (max) => {
  if (window.crypto?.getRandomValues) {
    const arr = new Uint32Array(1)
    window.crypto.getRandomValues(arr)
    return arr[0] % max
  }
  return Math.floor(Math.random() * max)
}

const generate = async () => {
  try {
    const res = await toolsApi.generatePassword({
      length: length.value,
      upper: useUpper.value,
      lower: useLower.value,
      digits: useDigits.value,
      symbols: useSymbols.value,
    })
    password.value = res.data.password
  } catch (e) {
    // Client-side fallback matching backend safe charset
    let chars = ''
    const guaranteed = []
    if (useUpper.value) {
      const set = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'
      chars += set
      guaranteed.push(set.charAt(randomIndex(set.length)))
    }
    if (useLower.value) {
      const set = 'abcdefghijklmnopqrstuvwxyz'
      chars += set
      guaranteed.push(set.charAt(randomIndex(set.length)))
    }
    if (useDigits.value) {
      const set = '0123456789'
      chars += set
      guaranteed.push(set.charAt(randomIndex(set.length)))
    }
    if (useSymbols.value) {
      chars += SAFE_SYMBOLS
      guaranteed.push(SAFE_SYMBOLS.charAt(randomIndex(SAFE_SYMBOLS.length)))
    }
    if (!chars) chars = 'abcdefghijklmnopqrstuvwxyz0123456789'

    const remaining = Math.max(0, length.value - guaranteed.length)
    const result = [...guaranteed]
    for (let i = 0; i < remaining; i++) {
      result.push(chars.charAt(randomIndex(chars.length)))
    }
    // Fisher-Yates shuffle
    for (let i = result.length - 1; i > 0; i--) {
      const j = randomIndex(i + 1)
      ;[result[i], result[j]] = [result[j], result[i]]
    }
    // Avoid leading '-'
    if (result[0] === '-') {
      const idx = result.findIndex((ch) => ch !== '-')
      if (idx > 0) {
        ;[result[0], result[idx]] = [result[idx], result[0]]
      }
    }
    password.value = result.join('')
  }
}

/**
 * Robust clipboard copy supporting modern Clipboard API with execCommand fallback.
 */
const copyToClipboard = async (text) => {
  if (!text) return false
  let ok = false

  if (navigator?.clipboard?.writeText) {
    try {
      await navigator.clipboard.writeText(text)
      ok = true
    } catch (e) {
      console.warn('navigator.clipboard.writeText failed, using execCommand fallback', e)
    }
  }

  if (!ok) {
    try {
      const textArea = document.createElement('textarea')
      textArea.value = text
      textArea.style.position = 'fixed'
      textArea.style.top = '0'
      textArea.style.left = '0'
      textArea.style.width = '2em'
      textArea.style.height = '2em'
      textArea.style.padding = '0'
      textArea.style.border = 'none'
      textArea.style.outline = 'none'
      textArea.style.boxShadow = 'none'
      textArea.style.background = 'transparent'
      document.body.appendChild(textArea)
      textArea.focus()
      textArea.select()
      ok = document.execCommand('copy')
      document.body.removeChild(textArea)
    } catch (err) {
      console.error('Fallback execCommand failed:', err)
      ok = false
    }
  }

  return ok
}

const copyPassword = async () => {
  if (!password.value) return
  const ok = await copyToClipboard(password.value)
  if (ok) {
    isCopied.value = true
    setTimeout(() => {
      isCopied.value = false
    }, 2000)
    toast.add({
      severity: 'success',
      summary: 'Скопировано',
      detail: `Пароль скопирован в буфер обмена`,
      life: 2500,
    })
  } else {
    toast.add({
      severity: 'warn',
      summary: 'Внимание',
      detail: 'Не удалось скопировать автоматически. Выделите пароль и нажмите Ctrl+C',
      life: 4000,
    })
  }
}

const usePassword = async () => {
  if (!password.value) return
  await copyToClipboard(password.value)
  emit('selected', password.value)
  visible.value = false
  toast.add({
    severity: 'success',
    summary: 'Пароль применен',
    detail: 'Пароль подставлен в форму и скопирован в буфер',
    life: 2500,
  })
}

const copyAndClose = async () => {
  await copyPassword()
  emit('selected', password.value)
  visible.value = false
}
</script>
