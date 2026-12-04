# Redmi AX3000（RA81）2.4 GHz REO 中断修复

适用设备是 Redmi AX3000（RA81），板型 `redmi,ax3000`，平台
`qualcommax/ipq50xx`。脚本只接受 ImmortalWrt 24.10-SNAPSHOT
`r0-cb4f52a`、内核 `6.6.137` 的指定原版 UBI 文件。机型名称相似或内核版本相同，
也要以完整的输入校验值为准。

## 症状和改动

当 2.4 GHz 失效而 5 GHz 仍可用时，检查日志和中断映射：

```sh
grep reo2host-status /proc/interrupts
dmesg | grep HAL_REO_CMD_UPDATE_RX_QUEUE
```

此镜像的旧映射为 `GIC-0 344`（SPI 312）。上游修正互换了
`reo2host-status` 和 `host2tcl-input-ring2` 的 SPI 312 与 334。
补丁写入这两处中断号并更新 FIT 内 DTB 的 CRC32、SHA-1，共修改 25 个字节。
内核程序、SquashFS 和 UBI 卷布局保持原样。

- [OpenWrt 上游修正 #21271](https://github.com/openwrt/openwrt/pull/21271)
- [同型号实测和后续讨论](https://github.com/openwrt/openwrt/issues/22583)
- [RA81 构建和双槽注意事项](https://github.com/yyefree/redmi-ax3000-ath11k-reo-fix)

## 生成镜像

1. 从[原版发布页](https://github.com/kmiit/Redmi_AX3000_immortalwrt/releases/tag/ci-redmi_ax3000-24.10-20260514-122123-UTC)下载
   [`immortalwrt-qualcommax-ipq50xx-redmi_ax3000-squashfs-factory.ubi`](https://github.com/kmiit/Redmi_AX3000_immortalwrt/releases/download/ci-redmi_ax3000-24.10-20260514-122123-UTC/immortalwrt-qualcommax-ipq50xx-redmi_ax3000-squashfs-factory.ubi)。
2. 下载本分支的 `apply_reo_fix.py`，放在同一目录。Python 3 无额外依赖。
3. 运行以下命令。原始文件保持原样；输出文件如果已存在，脚本会退出。

```sh
python3 apply_reo_fix.py \
  immortalwrt-qualcommax-ipq50xx-redmi_ax3000-squashfs-factory.ubi \
  ra81-reo-fixed-factory.ubi
```

| 文件 | SHA-256 |
| --- | --- |
| 原版 UBI | `b21e04d69ec745abe17bba46959d24059bca73271d8b85a97c3f465bb25affdb` |
| 修补 UBI | `cad8186e3de235fc385c46cd499492b7bec5d6df3ad8949df6a7ffaf57d9d8d1` |

## 升级前与刷后验证

- 先下载你自己的配置备份，记录当前启动槽。准备好网线和回退方式。
- 保留原厂 U-Boot 的 RA81 双槽升级逻辑。这个版本的检查程序接受 `factory.ubi`，镜像应走设备原有的升级入口。升级前先执行 `sysupgrade -T /tmp/ra81-reo-fixed-factory.ubi`，校验失败时停止。
- 确认你的恢复方式会让新槽上的 `/etc/init.d/uboot_env` 可执行，并保留有效的 `/etc/fw_env.config`。原版文件权限可能需要修正，否则首次启动后可能回滚。参见[双槽启动确认说明](https://github.com/yyefree/redmi-ax3000-ath11k-reo-fix/blob/main/docs/03-flash.md)。
- 重启后查 `/proc/cmdline` 确认已换槽，并用 `fw_printenv flag_boot_success flag_ota_reboot` 检查启动标志，应分别为 `1` 和 `0`。用 2.4 GHz 客户端实际连接和上网后，再查 `reo2host-status` 是否为 `GIC-0 366`。

实测一台 RA81 成功从备用槽启动，两个 2.4 GHz 客户端已关联，启动约六分钟时
确认中断有计数、没有新的 HAL_REO 错误。这次验证只覆盖初次启动；还需观察
48–72 小时和持续流量，才能评估是否复发。

## English summary

This branch reproduces the tested UBI image using an exact, SHA-256-guarded
25-byte patch. It targets only Redmi AX3000 RA81 with the upstream
`r0-cb4f52a` factory image linked above. It swaps GIC SPI 312 and 334 for
the IPQ5018 REO status and TCL ring, and updates the FIT FDT checksums.
Follow the linked RA81 dual-slot instructions before flashing, then confirm
the new slot, boot success, GIC 366 and real 2.4 GHz connectivity. The
reported test is an initial boot check, with longer stability still unverified.
