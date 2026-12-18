<template>
  <Dialog
    v-model:visible="visible"
    :modal="true"
    :style="{ width: '480px', maxWidth: '95vw' }"
    :closable="true"
    :dismissableMask="true"
  >
    <template #header>
      <div class="flex items-center gap-2.5">
        <div class="w-9 h-9 rounded-xl bg-amber-100 dark:bg-amber-950/70 text-amber-700 dark:text-amber-300 flex items-center justify-center shrink-0">
          <i class="pi pi-key text-base"></i>
        </div>
        <div class="min-w-0">
          <h3 class="text-base font-bold text-slate-900 dark:text-slate-100 leading-tight m-0">
            {{ modalTitle }}
          </h3>
          <p class="text-xs text-slate-500 dark:text-slate-400 mt-0.5 m-0 truncate">
            {{ company?.place_name || 'Новое заведение' }}
            <span v-if="company?.licence_type" class="text-slate-400"> • </span>
            <span v-if="company?.licence_type" class="font-medium text-slate-600 dark:text-slate-300">{{ company.licence_type }}</span>
            <span v-if="company?.server_name && actionType === 'manual'" class="text-slate-400"> • </span>
            <span v-if="company?.server_name && actionType === 'manual'" class="font-mono text-slate-600 dark:text-slate-300">{{ company.server_name }}</span>
          </p>
        </div>
      </div>
    </template>

    <div class="flex flex-col gap-4 py-1">
      <!-- Explanation & Partners Portal Block -->
      <div class="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/70 border border-slate-200 dark:border-slate-700 flex flex-col gap-2.5">
        <p class="text-xs text-slate-600 dark:text-slate-300 m-0 leading-relaxed">
          Для этого типа лицензии требуется временный технический доступ. Откройте <strong>Partners Portal</strong>, получите временные логин и пароль и введите их ниже.
        </p>

        <div class="flex items-center justify-between gap-2 flex-wrap pt-1 border-t border-slate-200/70 dark:border-slate-700/70">
          <div class="flex items-center gap-2 text-xs min-w-0 flex-wrap">
            <div class="flex items-center gap-1.5 min-w-0">
              <span class="text-slate-500 dark:text-slate-400 font-medium shrink-0">UID:</span>
              <span
                v-if="company?.uid"
                class="font-mono font-semibold text-slate-800 dark:text-slate-200 bg-white dark:bg-slate-900 px-1.5 py-0.5 rounded border border-slate-200 dark:border-slate-700 truncate max-w-[160px]"
                :title="company.uid"
              >
                {{ company.uid }}
              </span>
              <span v-else class="text-amber-600 dark:text-amber-400 italic">не указан</span>
            </div>

            <div v-if="company?.pp_id" class="flex items-center gap-1 min-w-0">
              <span class="text-slate-500 dark:text-slate-400 font-medium shrink-0">PP ID:</span>
              <span
                class="font-mono font-semibold text-blue-700 dark:text-blue-300 bg-blue-50 dark:bg-blue-950/60 px-1.5 py-0.5 rounded border border-blue-200 dark:border-blue-800"
                :title="`Прямая ссылка на карточку клиента (ID: ${company.pp_id})`"
              >
                {{ company.pp_id }}
              </span>
            </div>
          </div>

          <Button
            label="Partners Portal"
            icon="pi pi-external-link"
            severity="info"
            outlined
            size="small"
            class="shrink-0"
            :title="company?.pp_id ? `Открыть карточку клиента в Partners Portal (ID: ${company.pp_id})` : (company?.uid ? 'Скопировать UID и открыть Partners Portal' : 'Открыть Partners Portal')"
            @click="openPartnersPortal"
          />
        </div>
      </div>

      <!-- Session Cache Banner -->
      <div
        v-if="loadedFromSession"
        class="flex items-center justify-between gap-2 px-3 py-2 rounded-lg bg-blue-50/70 dark:bg-blue-950/40 border border-blue-200/80 dark:border-blue-800/70 text-xs text-blue-800 dark:text-blue-200"
      >
        <div class="flex items-center gap-1.5">
          <i class="pi pi-history text-[11px]"></i>
          <span>Подставлены временные данные из текущей сессии</span>
        </div>
        <button
          type="button"
          class="text-blue-600 dark:text-blue-300 hover:underline font-semibold cursor-pointer shrink-0"
          @click="handleClearSession"
        >
          Очистить
        </button>
      </div>

      <!-- Credentials Form -->
      <form class="flex flex-col gap-3" @submit.prevent="handleSubmit">
        <div>
          <label for="tech_access_login" class="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
            Временный логин
          </label>
          <InputText
            id="tech_access_login"
            ref="loginInputRef"
            v-model="login"
            placeholder="Введите временный логин"
            class="w-full font-mono text-sm"
            autocomplete="off"
            @keyup.enter="handleSubmit"
          />
        </div>

        <div>
          <label for="tech_access_password" class="block text-xs font-semibold text-slate-700 dark:text-slate-300 mb-1">
            Временный пароль
          </label>
          <div class="relative flex items-center">
            <InputText
              id="tech_access_password"
              v-model="password"
              :type="showPassword ? 'text' : 'password'"
              placeholder="Введите временный пароль"
              class="w-full font-mono text-sm !pr-9"
              autocomplete="new-password"
              @keyup.enter="handleSubmit"
            />
            <button
              type="button"
              tabindex="-1"
              class="absolute right-2.5 text-slate-400 hover:text-slate-600 dark:hover:text-slate-200 transition cursor-pointer"
              :title="showPassword ? 'Скрыть пароль' : 'Показать пароль'"
              @click="showPassword = !showPassword"
            >
              <i :class="showPassword ? 'pi pi-eye-slash text-xs' : 'pi pi-eye text-xs'"></i>
            </button>
          </div>
        </div>

        <p class="text-[11px] text-slate-400 dark:text-slate-500 m-0 flex items-center gap-1.5">
          <i class="pi pi-info-circle text-[11px] shrink-0"></i>
          <span>Данные запоминаются только в браузере на время сессии и не перезаписывают логин/пароль в базе.</span>
        </p>
      </form>
    </div>

    <template #footer>
      <div class="flex items-center justify-end gap-2 flex-wrap w-full">
        <Button
          label="Отмена"
          severity="secondary"
          text
          size="small"
          @click="handleCancel"
        />
        <Button
          v-if="actionType === 'manual' && company?.id"
          label="Обновить лицензию"
          icon="pi pi-sync"
          severity="warn"
          outlined
          size="small"
          :disabled="!canSubmit"
          @click="handleSubmit('license')"
        />
        <Button
          :label="submitButtonLabel"
          :icon="actionType === 'license' ? 'pi pi-sync' : 'pi pi-play'"
          severity="primary"
          size="small"
          :disabled="!canSubmit"
          @click="handleSubmit(actionType === 'license' ? 'license' : 'backoffice')"
        />
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { ref, computed, watch, nextTick } from 'vue'
import Dialog from 'primevue/dialog'
import Button from 'primevue/button'
import InputText from 'primevue/inputtext'
import { useToast } from 'primevue/usetoast'
import {
  getPartnersPortalUrl,
  extractPartnersPortalId,
  getTechAccessCredentials,
  saveTechAccessCredentials,
  clearTechAccessCredentials,
} from '../utils/techAccess'

const props = defineProps({
  modelValue: {
    type: Boolean,
    default: false,
  },
  company: {
    type: Object,
    default: null,
  },
  actionType: {
    type: String,
    default: 'backoffice', // 'backoffice' | 'license'
  },
})

const emit = defineEmits(['update:modelValue', 'confirm', 'cancel'])

const toast = useToast()

const visible = computed({
  get: () => props.modelValue,
  set: (val) => emit('update:modelValue', val),
})

const login = ref('')
const password = ref('')
const showPassword = ref(false)
const loadedFromSession = ref(false)
const loginInputRef = ref(null)

const modalTitle = computed(() => {
  if (props.actionType === 'manual') {
    return 'Технический доступ'
  }
  return props.actionType === 'license'
    ? 'Обновление лицензии — Технический доступ'
    : 'Запуск BackOffice — Технический доступ'
})

const submitButtonLabel = computed(() => {
  return props.actionType === 'license' ? 'Обновить лицензию' : 'Запустить BackOffice'
})

const canSubmit = computed(() => {
  return login.value.trim().length > 0 && password.value.length > 0
})

watch(() => props.modelValue, async (isOpen) => {
  if (isOpen) {
    showPassword.value = false
    const cached = getTechAccessCredentials(props.company)
    if (cached && (cached.login || cached.password)) {
      login.value = cached.login
      password.value = cached.password
      loadedFromSession.value = true
    } else {
      login.value = ''
      password.value = ''
      loadedFromSession.value = false
    }
    await nextTick()
    const el = loginInputRef.value?.$el
    if (el && typeof el.focus === 'function') {
      el.focus()
    }
  }
})

const copyUidToClipboard = async (uid) => {
  if (!uid) return false
  let copied = false
  try {
    if (navigator?.clipboard?.writeText) {
      await navigator.clipboard.writeText(uid)
      copied = true
    }
  } catch (e) {}
  if (!copied) {
    try {
      const textArea = document.createElement('textarea')
      textArea.value = uid
      textArea.style.position = 'fixed'
      textArea.style.opacity = '0'
      document.body.appendChild(textArea)
      textArea.focus()
      textArea.select()
      copied = document.execCommand('copy')
      document.body.removeChild(textArea)
    } catch (e) {}
  }
  return copied
}

const openPartnersPortal = async () => {
  const ppId = extractPartnersPortalId(props.company?.pp_id)
  if (ppId) {
    window.open(getPartnersPortalUrl(ppId), '_blank')
    return
  }
  const uid = props.company?.uid
  if (uid) {
    const ok = await copyUidToClipboard(uid)
    if (ok) {
      toast.add({
        severity: 'info',
        summary: 'Скопировано в буфер',
        detail: `UID: '${uid}'`,
        life: 2500,
      })
    }
  }
  window.open(getPartnersPortalUrl(''), '_blank')
}

const handleClearSession = () => {
  if (props.company) {
    clearTechAccessCredentials(props.company)
  }
  login.value = ''
  password.value = ''
  loadedFromSession.value = false
}

const handleCancel = () => {
  visible.value = false
  emit('cancel')
}

const handleSubmit = (selectedAction = null) => {
  if (!canSubmit.value) return
  const resolvedAction = typeof selectedAction === 'string'
    ? selectedAction
    : (props.actionType === 'license' ? 'license' : 'backoffice')

  const creds = {
    login: login.value.trim(),
    password: password.value,
    action: resolvedAction,
  }
  if (props.company) {
    saveTechAccessCredentials(props.company, creds)
  }
  visible.value = false
  emit('confirm', creds)
}
</script>
