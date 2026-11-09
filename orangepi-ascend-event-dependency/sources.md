# 官方来源与核查范围

1. [CANN 8.0.0：record_event](https://www.hiascend.com/doc_center/source/en/canncommercial/800/apiref/appdevgapi/aclpythondevg_01_0097.html)。核查记录捕获已提交任务、接口异步性及 record → wait → reset 生命周期；不将函数返回当成完成。
2. [CANN 8.0.0：Inter-Stream Synchronization](https://www.hiascend.com/document/detail/en/canncommercial/800/appdevg/aclpythondevg/aclpythondevg_0026.html)。核查示例中的双 Stream、record_event、stream_wait_event 与最终同步。页面导语和代码先后描述存在不一致，本文采用其代码的先 record 再 wait 顺序，并在实际安装环境验证。
3. [CANN 8.0.RC2.alpha002：create_event 及相邻 Event 接口](https://www.hiascend.com/document/detail/zh/CANNCommunityEdition/80RC2alpha002/apiref/appdevgapi/aclpythondevg_01_0105.html)。辅助核查 reset_event 为异步、等待方任务完成后再复位；此页版本不同于实机正式 8.0.0，接口支持性以保留的实机返回和验证证据为准。

材料只支持依赖和生命周期语义，不提供本项目性能保证。所有性能数字来自本项目正式 CSV。博客不放这些外部链接，使用本地配图。未测设备内部 Event 时间戳，也未采集硬件 trace。
