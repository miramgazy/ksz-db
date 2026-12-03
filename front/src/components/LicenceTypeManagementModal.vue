<template>
  <Dialog
    v-model:visible="visible"
    header="Управление типами лицензий"
    :modal="true"
    :style="{ width: '580px', maxWidth: '95vw' }"
  >
    <div class="flex flex-col gap-4 py-2">
      <!-- Add New Licence Type Form -->
      <div class="flex flex-col gap-2.5 p-3 bg-slate-50 dark:bg-slate-800/80 border border-slate-200 dark:border-slate-700 rounded-xl">
        <div class="flex items-center gap-2">
          <InputText
            v-model="newTypeName"
            placeholder="Название типа лицензии (например: CloudPro)"
            class="w-full text-sm"
            @keyup.enter="addType"
          />
          <Button
            label="Добавить"
            icon="pi pi-plus"
            size="small"
            class="shrink-0"
            :loading="adding"
            @click="addType"
          />
        </div>
        <label class="inline-flex items-center gap-2 text-xs text-slate-600 dark:text-slate-300 cursor-pointer select-none w-fit">
          <Checkbox v-model="newTypeTechAccess" :binary="true" inputId="new_lt_tech_access" />
          <span>Технический доступ (запрос логина/пароля из Partners Portal)</span>
        </label>
      </div>

      <!-- Types List -->
      <div class="flex flex-col gap-1.5 max-h-80 overflow-y-auto pr-1">
        <div v-if="loading" class="text-center py-6 text-slate-400 dark:text-slate-500">
          <i class="pi pi-spin pi-spinner text-2xl"></i>
        </div>

        <div v-else-if="!types.length" class="text-center py-6 text-slate-400 dark:text-slate-500 text-sm">
          Список типов лицензий пуст. Добавьте первый тип выше.
        </div>

        <div
          v-for="item in types"
          :key="item.id"
          class="flex items-center justify-between gap-2 p-2.5 rounded-lg border border-slate-200 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-800/60 transition"
        >
          <!-- Editing Mode -->
          <div v-if="editingId === item.id" class="flex flex-col gap-2 w-full">
            <div class="flex items-center gap-2 w-full">
              <InputText v-model="editTypeName" class="w-full text-xs" @keyup.enter="saveEditType(item.id)" />
              <Button icon="pi pi-check" size="small" severity="success" text @click="saveEditType(item.id)" />
              <Button icon="pi pi-times" size="small" severity="secondary" text @click="editingId = null" />
            </div>
            <label class="inline-flex items-center gap-2 text-xs text-slate-600 dark:text-slate-300 cursor-pointer select-none w-fit">
              <Checkbox v-model="editTypeTechAccess" :binary="true" :inputId="`edit_lt_tech_${item.id}`" />
              <span>Технический доступ</span>
            </label>
          </div>

          <!-- Normal Display Mode -->
          <div v-else class="flex items-center justify-between gap-3 w-full">
            <div class="flex items-center gap-2 min-w-0">
              <i class="pi pi-key text-blue-500 dark:text-blue-400 text-xs shrink-0"></i>
              <span class="text-sm font-semibold text-slate-800 dark:text-slate-100 truncate">{{ item.name }}</span>
            </div>

            <div class="flex items-center gap-2 shrink-0">
              <label
                class="inline-flex items-center gap-1.5 text-xs px-2 py-1 rounded-md border transition cursor-pointer select-none"
                :class="item.requires_tech_access
                  ? 'bg-amber-50/70 dark:bg-amber-950/40 border-amber-200 dark:border-amber-800/70 text-amber-800 dark:text-amber-300'
                  : 'bg-slate-50/60 dark:bg-slate-800/40 border-slate-200/80 dark:border-slate-700 text-slate-500 dark:text-slate-400'"
                title="Запрашивать временный логин и пароль из Partners Portal при запуске BackOffice и обновлении лицензии"
              >
                <Checkbox
                  :modelValue="!!item.requires_tech_access"
                  :binary="true"
                  :disabled="togglingId === item.id"
                  @update:modelValue="(val) => toggleTechAccess(item, val)"
                />
                <span>Технический доступ</span>
              </label>

              <div class="flex items-center gap-0.5">
                <Button
                  icon="pi pi-pencil"
                  size="small"
                  severity="secondary"
                  text
                  rounded
                  title="Редактировать"
                  @click="startEditType(item)"
                />
                <Button
                  icon="pi pi-trash"
                  size="small"
                  severity="danger"
                  text
                  rounded
                  title="Удалить тип лицензии"
                  @click="deleteType(item)"
                />
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <template #footer>
      <div class="flex justify-end">
        <Button label="Закрыть" severity="secondary" text @click="visible = false" />
      </div>
    </template>
  </Dialog>
</template>

<script setup>
import { ref, watch } from 'vue'
import Dialog from 'primevue/dialog'
import Button from 'primevue/button'
import InputText from 'primevue/inputtext'
import Checkbox from 'primevue/checkbox'
import { useToast } from 'primevue/usetoast'
import { useConfirm } from 'primevue/useconfirm'
import { licenceTypesApi } from '../api/licenceTypes'

const props = defineProps({
  modelValue: Boolean,
})
const emit = defineEmits(['update:modelValue', 'updated'])

const toast = useToast()
const confirm = useConfirm()

const visible = ref(props.modelValue)
watch(() => props.modelValue, (val) => {
  visible.value = val
  if (val) loadTypes()
})
watch(visible, (val) => emit('update:modelValue', val))

const loading = ref(false)
const adding = ref(false)
const togglingId = ref(null)
const types = ref([])
const newTypeName = ref('')
const newTypeTechAccess = ref(false)

const editingId = ref(null)
const editTypeName = ref('')
const editTypeTechAccess = ref(false)

const loadTypes = async () => {
  loading.value = true
  try {
    const res = await licenceTypesApi.getLicenceTypes({ page_size: 200 })
    types.value = res.data.results || res.data
  } catch (err) {
    toast.add({ severity: 'error', summary: 'Ошибка', detail: 'Не удалось загрузить типы лицензий', life: 2500 })
  } finally {
    loading.value = false
  }
}

const addType = async () => {
  const name = newTypeName.value.trim()
  if (!name) return

  adding.value = true
  try {
    await licenceTypesApi.createLicenceType({
      name,
      requires_tech_access: !!newTypeTechAccess.value,
    })
    toast.add({ severity: 'success', summary: 'Успешно', detail: `Тип лицензии '${name}' добавлен`, life: 2500 })
    newTypeName.value = ''
    newTypeTechAccess.value = false
    await loadTypes()
    emit('updated')
  } catch (err) {
    toast.add({ severity: 'error', summary: 'Ошибка', detail: err.message, life: 3000 })
  } finally {
    adding.value = false
  }
}

const toggleTechAccess = async (item, newVal) => {
  const prev = !!item.requires_tech_access
  item.requires_tech_access = !!newVal
  togglingId.value = item.id
  try {
    await licenceTypesApi.updateLicenceType(item.id, { requires_tech_access: !!newVal })
    toast.add({
      severity: 'success',
      summary: item.name,
      detail: newVal ? 'Технический доступ включён' : 'Технический доступ отключён',
      life: 2000,
    })
    emit('updated')
  } catch (err) {
    item.requires_tech_access = prev
    toast.add({ severity: 'error', summary: 'Ошибка', detail: err.message || 'Не удалось обновить настройку', life: 3000 })
  } finally {
    togglingId.value = null
  }
}

const startEditType = (item) => {
  editingId.value = item.id
  editTypeName.value = item.name
  editTypeTechAccess.value = !!item.requires_tech_access
}

const saveEditType = async (id) => {
  const name = editTypeName.value.trim()
  if (!name) return

  try {
    await licenceTypesApi.updateLicenceType(id, {
      name,
      requires_tech_access: !!editTypeTechAccess.value,
    })
    toast.add({ severity: 'success', summary: 'Успешно', detail: 'Тип лицензии обновлен', life: 2000 })
    editingId.value = null
    await loadTypes()
    emit('updated')
  } catch (err) {
    toast.add({ severity: 'error', summary: 'Ошибка', detail: err.message, life: 3000 })
  }
}

const deleteType = (item) => {
  confirm.require({
    message: `Удалить тип лицензии '${item.name}'?`,
    header: 'Подтверждение удаления',
    icon: 'pi pi-exclamation-triangle',
    acceptLabel: 'Удалить',
    rejectLabel: 'Отмена',
    acceptClass: 'p-button-danger',
    accept: async () => {
      try {
        await licenceTypesApi.deleteLicenceType(item.id)
        toast.add({ severity: 'success', summary: 'Успешно', detail: 'Тип лицензии удален', life: 2000 })
        await loadTypes()
        emit('updated')
      } catch (err) {
        toast.add({ severity: 'error', summary: 'Ошибка', detail: err.message, life: 3000 })
      }
    },
  })
}
</script>
