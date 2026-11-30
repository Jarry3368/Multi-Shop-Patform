<template>
  <div>
    <TopBar></TopBar>
    <SearchHeader></SearchHeader>

    <div class="container width_1200">
      <h1 class="page-title">文章帮助中心</h1>
      <div class="layoutAll">
        <el-aside class="side-bar" width="220px">
          <div class="article-cate">文章分类</div>
          <p v-if="categoryError" role="alert" class="load-message">
            分类加载失败，可先浏览全部文章。
            <el-button link type="primary" :loading="categoryLoading" @click="getCateList">重试分类</el-button>
          </p>
          <el-button link type="primary" @click="onSelect('')">全部文章</el-button>
          <el-menu
            class="side-menu"
            :key="menuKey"
            :default-active="String(activeName)"
            :default-openeds="openName"
            @select="onSelect"
          >
            <template v-for="(menu, index) in list" :key="menu.id || index">
              <el-sub-menu v-if="menu.children && menu.children.length" :index="String(menu.id)">
                <template #title>
                  <span @click="onSelect(menu.id)">{{ menu.articleCategoryName }}</span>
                </template>
                <el-menu-item
                  v-for="(child, i) in menu.children"
                  :key="child.id || i"
                  :index="String(child.id)"
                >{{ child.articleCategoryName }}</el-menu-item>
              </el-sub-menu>
              <el-menu-item v-else :index="String(menu.id)">{{ menu.articleCategoryName }}</el-menu-item>
            </template>
          </el-menu>
        </el-aside>
        <el-main class="content">
          <div v-if="contentError" role="alert" class="load-message">
            {{ contentError }}
            <el-button link type="primary" @click="retryContent">重新加载</el-button>
          </div>
          <el-skeleton v-if="contentLoading" :rows="5" animated />
          <div class="cate-intro" v-show="showList && !contentLoading && !contentError">
            <h3>{{ activeCateName || '全部文章' }}</h3>
            <p>{{ cateIntro }}</p>
          </div>
          <ul class="article-list" v-show="showList && !contentLoading && !contentError">
            <li v-if="!articleList.length" class="article-empty">本分类下暂无文章，可查看上方介绍或切换其他分类。</li>
            <li v-for="(article, index) in articleList" :key="article.id || index" @click="getDetail(article.id)">
              {{ article.title }}
            </li>
          </ul>
          <el-pagination v-if="showList && !contentLoading && !contentError && total > params.pageSize"
            :current-page="params.pageNumber" :page-size="params.pageSize" :total="total"
            layout="prev, pager, next" @current-change="changePage" />
          <div v-show="!showList && !contentLoading && !contentError" class="article-detail">
            <button type="button" class="back-btn" @click="getList()">返回列表</button>
            <h2>{{ detail.title }}</h2>
            <div class="article-html" v-html="detail.content"></div>
          </div>
        </el-main>
      </div>
    </div>
  </div>
</template>

<script setup>
import { computed, onMounted, reactive, ref } from 'vue'
import TopBar from '@/components/indexDecorate/components/TopBar.vue';
import SearchHeader from '@/components/indexDecorate/components/SearchHeader.vue';
import { useRoute } from 'vue-router'
import { articleCateList, articleDetail, articleList as fetchArticleList } from '@/api/common.js'

defineOptions({ name: 'ArticleIndex' })

const route = useRoute()

const list = ref([])
const detail = ref({})
const articleList = ref([])
const activeName = ref('')
const openName = ref([])
const menuKey = ref(0)
const params = reactive({ pageNumber: 1, pageSize: 20, categoryId: '', sort: 'sort' })
const showList = ref(true)
const total = ref(0)
const categoryError = ref(false)
const categoryLoading = ref(false)
const contentError = ref('')
const contentLoading = ref(false)
const detailId = ref('')
let contentRequestId = 0

/** 各分类介绍文案（按分类名匹配，覆盖不到的走兜底文案） */
const CATE_INTRO = {
  商品管理: '商品发布、编辑、规格设置、库存管理与促销计算规则等操作指南，帮助商家高效管理店内餐饮食材商品。',
  店铺开店: '商家入驻流程、资质要求与账号注册指引，三步开启您的餐饮食材生意。',
  订单管理: '订单发货、收货地址修改、发货时效等说明，保障每一笔订单高效履约。',
  营销管理: '满减、秒杀、拼团、优惠券等营销工具的使用教程，助力店铺提升销量与复购。',
  设置: '店铺基础信息、客服坐席、物流配送等设置指引，打造专业的店铺形象。',
  财务管理: '对账流程、流水查询、结算规则说明，让资金往来清晰透明。',
  常见问题: '买家与商家最常咨询的问题汇总，快速找到您关心的答案。',
  关于我们: '了解 PetSX 甄选——专注餐饮食材的甄选平台，产地直采、冷链直达。',
  平台信息: '平台资质证照、用户协议、隐私策略等信息的公示与说明。',
  平台公告: '平台功能更新、活动规则与重要公告，第一时间掌握平台动态。',
  店铺入驻协议: '商家入驻 PetSX 甄选的法律协议文本，入驻前请仔细阅读。',
  招商代理: '招商合作与区域代理政策说明，携手拓展餐饮食材市场。',
  公告: '平台运营相关的操作教程与规则说明。'
}
const activeCateName = computed(() => {
  const key = String(activeName.value || '')
  if (!key) return ''
  const find = (nodes) => {
    for (const n of nodes || []) {
      if (String(n.id) === key) return n.articleCategoryName
      const hit = find(n.children)
      if (hit) return hit
    }
    return ''
  }
  return find(list.value)
})
const cateIntro = computed(() => CATE_INTRO[activeCateName.value] || '这里是 PetSX 甄选帮助中心，点击文章标题即可查看详细内容。')

/** 切换分类时重置分页，并使之前的列表或正文请求失效。 */
function onSelect(id) {
  activeName.value = id
  params.pageNumber = 1
  return getList(id)
}

/** 独立加载分类；分类服务不可用时保留全部文章入口，不阻断正文和列表。 */
async function getCateList() {
  if (categoryLoading.value) return
  categoryLoading.value = true
  categoryError.value = false
  try {
    const res = await articleCateList({ skipMessage: true })
    if (!res.success || !Array.isArray(res.result)) throw new Error('分类响应无效')
    list.value = res.result
    openName.value = list.value.filter(item => Array.isArray(item.children) && item.children.length)
      .map(item => String(item.id))
    menuKey.value++
  } catch {
    categoryError.value = true
  } finally {
    categoryLoading.value = false
  }
}

/** 按分类分页查询公开文章；只接收最新一次请求结果，失败不冒充空列表。 */
async function getList(id = activeName.value) {
  const requestId = ++contentRequestId
  showList.value = true
  contentLoading.value = true
  contentError.value = ''
  params.categoryId = id || ''
  try {
    const res = await fetchArticleList({ ...params }, { skipMessage: true })
    if (!res.success || !Array.isArray(res.result?.records)) throw new Error('列表响应无效')
    if (requestId !== contentRequestId) return
    articleList.value = res.result.records
    total.value = Number(res.result.total) || 0
  } catch {
    if (requestId === contentRequestId) contentError.value = '文章加载失败，请稍后重试。'
  } finally {
    if (requestId === contentRequestId) contentLoading.value = false
  }
}

/** 加载指定文章；失败可原地重试，过时的正文响应不得覆盖用户新选择。 */
async function getDetail(id) {
  const requestId = ++contentRequestId
  detailId.value = id
  showList.value = false
  contentLoading.value = true
  contentError.value = ''
  try {
    const res = await articleDetail(id, { skipMessage: true })
    if (!res.success || !res.result) throw new Error('文章不存在')
    if (requestId !== contentRequestId) return
    detail.value = res.result
  } catch {
    if (requestId === contentRequestId) contentError.value = '文章详情加载失败或已不存在，请稍后重试。'
  } finally {
    if (requestId === contentRequestId) contentLoading.value = false
  }
}

/** 重试当前列表或正文，保留分类和分页条件。 */
function retryContent() {
  return showList.value ? getList() : getDetail(detailId.value)
}

/** 切换文章列表页码，沿用当前分类。 */
function changePage(page) {
  params.pageNumber = page
  return getList()
}

onMounted(() => {
  getCateList()
  if (route.query.id) getDetail(route.query.id)
  else getList()
})
</script>

<style scoped lang="scss">
.load-message {
  padding: 12px;
  color: #64748b;
  font-size: 13px;
}

.container {
  margin: 0 auto;
  padding: 20px 0 40px;
}

.page-title {
  margin: 0 0 16px;
  color: #171A26;
  font-size: 20px;
  font-weight: 600;
  line-height: 28px;
}

.layoutAll {
  display: flex;
  align-items: stretch;
  gap: 16px;
}

.side-bar,
.content {
  background: #fff;
  border: 1px solid #eee;
  border-radius: 4px;
}

.side-bar {
  display: flex;
  flex-direction: column;
  flex-shrink: 0;
  overflow: hidden;
}

.article-cate {
  height: 48px;
  padding: 0 16px;
  border-bottom: 1px solid #f0f0f0;
  color: #171A26;
  font-size: 15px;
  font-weight: 600;
  line-height: 48px;
}

.side-menu {
  flex: 1;
  border-right: none;
  padding: 8px 0 12px;

  :deep(.el-sub-menu__title),
  :deep(.el-menu-item) {
    height: 40px;
    line-height: 40px;
    color: #171A26;
    font-size: 14px;
  }

  :deep(.el-sub-menu__title:hover),
  :deep(.el-menu-item:hover) {
    background: #fafafa;
    color: $theme_color;
  }

  :deep(.el-menu-item.is-active),
  :deep(.el-sub-menu.is-active > .el-sub-menu__title) {
    background: #fff5f4;
    color: $theme_color;
  }
}

.content {
  flex: 1;
  min-width: 0;
  padding: 4px 28px 12px;
}

.cate-intro {
  margin: 14px 0 6px;
  padding: 14px 18px;
  background: #fff8f5;
  border-left: 3px solid $theme_color;
  border-radius: 4px;

  h3 {
    margin: 0 0 6px;
    color: #171a26;
    font-size: 16px;
    font-weight: 600;
    line-height: 24px;
  }

  p {
    margin: 0;
    color: #64748b;
    font-size: 14px;
    line-height: 22px;
  }
}

.article-list {
  margin: 0;
  padding: 0;
  list-style: none;
  li {
    margin: 0 -28px;
    padding: 16px 28px;
    border-bottom: 1px solid #f0f0f0;
    color: #171A26;
    font-size: 15px;
    line-height: 22px;
    cursor: pointer;

    &:last-child {
      border-bottom: none;
    }

    &:hover {
      background: #fafafa;
      color: $theme_color;
    }
  }
}

.article-empty {
  color: #999 !important;
  cursor: default !important;

  &:hover {
    color: #999 !important;
  }
}

.back-btn {
  margin-top: 16px;
  padding: 0;
  border: none;
  background: none;
  color: #438cde;
  font-family: inherit;
  font-size: 14px;
  line-height: 22px;
  cursor: pointer;

  &:hover {
    color: $theme_color;
  }
}

.article-detail h2 {
  margin: 16px 0 20px;
  color: #171A26;
  font-size: 22px;
  font-weight: 600;
  line-height: 32px;
}

.article-html {
  color: #333;
  font-size: 15px;
  line-height: 1.8;
  word-break: break-word;

  :deep(img) {
    max-width: 100%;
    height: auto;
  }

  :deep(p) {
    margin: 0 0 12px;
  }
}
</style>
