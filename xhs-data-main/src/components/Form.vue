<script>
import { bitable, FieldType } from '@lark-base-open/js-sdk';
import { ref, reactive, onMounted } from 'vue';

import {
  ElButton,
  ElForm,
  ElFormItem,
  ElSelect,
  ElOption,
  ElInput,
} from 'element-plus';

export default {
  components: {
    ElButton,
    ElForm,
    ElFormItem,
    ElSelect,
    ElOption,
    ElInput,
  },
  setup() {
    const formData = ref({ table: '', xhs_cookie: '' });

    const tableMetaList = ref([]);

    const checkAll = ref(false)
    const isIndeterminate = ref(true)
    const lables = ['标题', '内容', '标签', '点赞', '评论', '收藏', '分享', '达人昵称', '达人主页', '发布时间', '笔记图片']
    const log_str = ref('')
    const checkList = ref([])

    const handleCheckAllChange = (val) => {
      checkList.value = val ? lables : []
      isIndeterminate.value = false
    }
    const handleCheckedLablesChange = (value) => {
      const checkedCount = value.length
      checkAll.value = checkedCount === lables.length
      isIndeterminate.value = checkedCount > 0 && checkedCount < lables.length
    }
    const fieldCheck = async () => {
      const tableId = formData.value.table;
      if (tableId) {
        log_str.value += '表ID存在\n'
        const table = await bitable.base.getTableById(tableId)
        for (const label of checkList.value) {
          var isExist = false
          try {
            const field = await table.getFieldByName(label);
            isExist = await table.isFieldExist(field.id);
            if (isExist) {
              log_str.value += label + '字段存在\n'
            } else {
              log_str.value += label + '字段不存在\n'
            }
          } catch (error) {
            log_str.value += error
          }
          if (!isExist) {
            log_str.value += '创建' + label + '字段\n'
            await table.addField({ type: FieldType.Text, name: label });
          }
        }

        log_str.value += '===校验所选字段是否存在===\n'
        var flag = true
        for (const label of checkList.value) {
          const field = await table.getFieldByName(label);
          const isExist = await table.isFieldExist(field.id);
          if (!isExist) {
            log_str.value += `字段${label} 不存在\n`
            flag = false
          }
        }
        if (flag) {
          log_str.value += `所选字段已存在\n`
        }
        return flag
      }
    }

    const getData = async () => {
      log_str.value += `============开始获取数据============\n`
      console.log(checkList.value)
      const xhs_cookie = formData.value.xhs_cookie
      if (!xhs_cookie) {
        log_str.value += `cookie不能为空...\n`
        log_str.value += `运行结束...\n`
        return
      }
      try {
        const tableId = formData.value.table;
        if (tableId) {
          const table = await bitable.base.getTableById(tableId);
          const recordList = await table.getRecordList();
          for (const record of recordList) {
            const note_link_field = await table.getField('笔记链接');
            const note_link_cell = await record.getCellByField(note_link_field);
            const note_link = await note_link_cell.getValue();
            const note_url = note_link[0]['text']
            if (!note_url) {
              continue;
            }
            // 后端地址
            const url = 'http://127.0.0.1:5000/api/xhs/note'
            const params = {
              url: note_url,
              cookie: xhs_cookie,
            }
            const xhs_response = await fetch(url, {
              method: 'POST',
              headers: {
                'Content-Type': 'application/json',
              },
              body: JSON.stringify(params),
            });
            if (!xhs_response.ok) {
              log_str.value += `请求失败: ${xhs_response.status}\n`
              log_str.value += `运行结束...\n`
              return
            }
            const response_json = await xhs_response.json();

            if (response_json['status'] !== 'success') {
              log_str.value += `数据获取失败,请检查cookie\n`
              log_str.value += `运行结束...\n`
              return
            }
            const xhs_data = response_json['data'];
            const data_dict = {}
            const title = xhs_data.title
            data_dict['标题'] = title
            const content = xhs_data.content
            data_dict['内容'] = content
            const tags = xhs_data.tag_str
            data_dict['标签'] = tags
            const like = xhs_data.likedCount
            data_dict['点赞'] = like
            const comment = xhs_data.commentCount
            data_dict['评论'] = comment
            const collect = xhs_data.collectedCount
            data_dict['收藏'] = collect
            const share = xhs_data.shareCount
            data_dict['分享'] = share
            const images = xhs_data.image_str
            data_dict['笔记图片'] = images
            const nickname = xhs_data.nickname
            data_dict['达人昵称'] = nickname
            const user_link = xhs_data.userLink
            data_dict['达人主页'] = user_link
            const time = xhs_data.time
            data_dict['发布时间'] = time
            const fields = {}
            for (const label of checkList.value) {
              const field = await table.getField(label)
              fields[[field.id]] = data_dict[label]
            }
            const res = await table.setRecord(record['id'], {
              fields
            });
            log_str.value += `数据ID:${res}...\n`
          }
        }
      } catch (error) {
        console.log(error.message);
        log_str.value += `程序出错:${error.message}...\n`
        log_str.value += `运行结束...\n`
      }
      log_str.value += `============数据获取完成============\n`
    };

    onMounted(async () => {
      try {
        const [tableList, selection] = await Promise.all([
          bitable.base.getTableMetaList(),
          bitable.base.getSelection()
        ]);
        formData.value.table = selection.tableId;
        tableMetaList.value = tableList;
      } catch (error) {
        console.error('初始化失败:', error);
      }
    });

    return {
      formData,
      tableMetaList,
      getData,
      checkList,
      lables,
      handleCheckAllChange,
      handleCheckedLablesChange,
      isIndeterminate,
      checkAll,
      fieldCheck,
      log_str
    };
  },
};
</script>

<template>
  <span>
    依据小红书笔记链接，获取笔记相关数据。
  </span>
  <br>
  <br>
  <span>
    免责声明：本工具仅供学习交流使用，不得用于任何商业目的。使用本工具获取的数据，用户应当遵守相关法律法规，不得用于侵犯他人合法权益。开发者对使用本工具产生的任何后果不承担责任。
  </span>
  <br>
  <br>
  <el-form ref="form" class="form" :model="formData" label-position="top">
    <el-form-item label="小红书cookie" size="large">
      <el-input v-model="formData.xhs_cookie" />
    </el-form-item>
    <el-form-item label="选择数据表" size="large">
      <el-select v-model="formData.table" placeholder="请选择数据表" style="width: 100%">
        <el-option v-for="meta in tableMetaList" :key="meta.id" :label="meta.name" :value="meta.id" />
      </el-select>
    </el-form-item>
    <el-checkbox v-model="checkAll" :indeterminate="isIndeterminate" @change="handleCheckAllChange">
      选择全部
    </el-checkbox>
    <el-checkbox-group v-model="checkList" @change="handleCheckedLablesChange">
      <el-checkbox v-for="lable in lables" :key="lable" :label="lable">{{
        lable
      }}</el-checkbox>
    </el-checkbox-group>
    <el-button type="primary" plain size="large" @click="fieldCheck">字段校验</el-button>
    <el-button type="primary" plain size="large" @click="getData">获取数据</el-button>

    <el-form-item label="日志记录" size="large">
      <el-input type="textarea" rows="10" v-model="log_str" />
    </el-form-item>
  </el-form>
</template>

<style scoped>
.form :deep(.el-form-item__label) {
  font-size: 16px;
  color: var(--el-text-color-primary);
  margin-bottom: 0;
}

.form :deep(.el-form-item__content) {
  font-size: 16px;
}
</style>
