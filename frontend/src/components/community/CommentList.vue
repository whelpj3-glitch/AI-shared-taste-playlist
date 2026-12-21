<script setup>defineProps({comments:{type:Array,default:()=>[]}})</script>
<template><ul><li v-for="comment in comments" :key="comment.id">{{comment.user}} · {{comment.content}}</li></ul></template>
