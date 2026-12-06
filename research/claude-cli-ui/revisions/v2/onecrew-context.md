# OneCrew được đối chiếu trong nghiên cứu
Phạm vi quan sát là bản lab Mac. Các ảnh người giao việc đã gửi trong chat cho thấy một màn đầu nhiều mã nội bộ và màn “Lời trả của lead” từng hiện thẳng JSON. Người dùng muốn đọc kết quả việc giao trước, sau đó mới mở phân công, các lời trả và phần đã dùng.
Phần dưới là các dòng trong mã giao diện đã mở ở lab, có tên tệp và dòng tại thời điểm chụp. Đây là bằng chứng về mã nguồn của phiên bản này. Trải nghiệm của người dùng khác và mức dễ dùng của thiết kế mới vẫn cần kiểm tra riêng.

Tệp plugins/onecrew/hooks/register.tsx, SHA-256 ac9249e87565a13ce82af4cfe8687aa0743eaf5791faf787408b27367a22b8f5

457  <Button plain hotkey="d" label="Đọc báo cáo tổng hợp" onPress={()=>navigate('overview')}/>
458  <Button plain hotkey="s" label="Xem căn cứ kiểm tra" onPress={()=>navigate('evidence')}/>
459  <Button plain hotkey="t" label="Xem từng người được giao gì và trả lời gì" onPress={()=>navigate('team')}/>
513  if (run.parent && !documents) options.push({ value: 'lead', label: 'Trưởng nhóm đã sửa gì?' })
579  <Button key="exchange" plain hotkey="g" label="Lời giao và lời trả gốc" onPress={() => navigate('exchange')}/>
601  const originalButton = <Button plain hotkey="v" label="Xem nguyên văn kỹ thuật" onPress={() => navigate('leadOriginal')}/>
619  'Có phản hồi được lưu. Chưa đối chiếu được các đoạn trong phản hồi với bản tài liệu cuối.', originalButton)
622  return <Box flexDirection="column">{headline('Trưởng nhóm đã sửa gì?')}
650  return [item.title,item.body,targets?.length ? 'Cùng dẫn nguồn trong bản đính chính · '+targets.join(', ') : '']
