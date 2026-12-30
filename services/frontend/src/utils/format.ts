// Che số CCCD khi hiển thị trong danh sách: chỉ giữ 4 số cuối.
// Dữ liệu gốc không đổi; hàm này chỉ dùng cho hiển thị.
export const maskCard = (v?: string | null): string => (v ? `•••• ${v.slice(-4)}` : '—');

export function classifierName(version?: string) {
  if (version === 'densenet121_crop_bce') return 'DenseNet-121 BCE';
  if (version === 'resnet18_crop') return 'ResNet18';
  return version || 'Chưa rõ phiên bản';
}
