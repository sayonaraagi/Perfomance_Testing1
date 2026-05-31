#!/usr/bin/env python3
import os
import sys
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.ticker import ScalarFormatter

# Проверяем аргументы
if len(sys.argv) < 2:
    print("Использование: python performance_testing_script.py 10.csv 50.csv 100.csv 300.csv")
    sys.exit(1)

all_data = []

# Чтение файлов
for file_path in sys.argv[1:]:
    if not os.path.exists(file_path):
        print(f"Файл {file_path} не найден, пропускаем.")
        continue

    # Вытаскием количество потоков из имени (например, "10.csv" -> 10)
    threads = int(os.path.basename(file_path).split('.')[0])

    df = pd.read_csv(file_path)
    df.columns = df.columns.str.strip().str.lower()  # приводим колонки к нижнему регистру
    df['threads'] = threads
    all_data.append(df)

if not all_data:
    print("Нет данных для построения графиков.")
    sys.exit(1)

main_df = pd.concat(all_data, ignore_index=True)

# Строим график для каждого запроса (label)
for label, group in main_df.groupby('label'):
    group = group.sort_values('threads')
    thread_counts = sorted(group['threads'].unique())

    plot_data = []
    throughput_data = []

    fig, ax1 = plt.subplots(figsize=(10, 6))
    ax1.set_yscale('log')

    # Собираем метрики по каждому шагу нагрузки
    for idx, thread in enumerate(thread_counts, start=1):
        sub_group = group[group['threads'] == thread]
        plot_data.append(sub_group['elapsed'].values)

        # Расчет RPS (Throughput)
        test_length = (sub_group['timestamp'].max() - (
                    sub_group['timestamp'].min() - sub_group['elapsed'].min())) / 1000.0
        success_count = sub_group[sub_group['success'].astype(str).str.lower().str.strip() == 'true'].shape[0]
        throughput_data.append(success_count / test_length if test_length > 0 else 0)

        # Рисуем ошибки (если есть) прямо во время цикла
        errors = sub_group[sub_group['success'].astype(str).str.lower().str.strip() != 'true']
        if not errors.empty:
            ax1.scatter([idx] * len(errors), errors['elapsed'], color='r', marker='x', s=40, zorder=3)

    # Отрисовка Boxplot (Время отклика)
    bp = ax1.boxplot(plot_data, patch_artist=True, sym='+', whis=1.5,
                     boxprops=dict(facecolor='#8CFF6F', color='g'),
                     capprops=dict(color='g'), whiskerprops=dict(color='g'),
                     medianprops=dict(color='black'), flierprops=dict(markeredgecolor='#8CFF6F'))

    # Отрисовка RPS (Пропускная способность) — ИСПРАВЛЕНО: markersize вместо labelsize
    ax2 = ax1.twinx()
    ax2.plot(range(1, len(thread_counts) + 1), throughput_data, 'o-', color='#708DFF', linewidth=2, markersize=8)

    # Названия и подписи графиков
    ax1.set_title(f"Performance Report: {label}", fontsize=14, pad=15)
    ax1.set_xlabel('Number of concurrent requests (Threads)', fontsize=12)
    ax1.set_ylabel('Response Time (Milliseconds, Log Scale)', fontsize=12)
    ax2.set_ylabel('Throughput (Requests per second)', fontsize=12)

    # Настройка осей
    ax1.set_xticks(range(1, len(thread_counts) + 1))
    ax1.set_xticklabels(thread_counts)
    ax1.yaxis.set_major_formatter(ScalarFormatter())
    ax1.set_ylim(bottom=1)  # Время ответа не может быть меньше 1мс на лог-шкале

    # Сетка
    ax1.yaxis.grid(True, linestyle='-', which='major', color='grey', alpha=0.3)
    ax1.set_axisbelow(True)

    # Легенда
    labels = ['Response Time (Box)', 'Throughput (RPS)', 'Failures (X)']
    handles = [bp['boxes'][0], ax2.lines[0], plt.Line2D([0], [0], marker='x', color='r', linestyle='')]
    ax1.legend(handles, labels, loc='upper left')

    plt.tight_layout()

    # Сохранение и автоматическое открытие
    safe_label = "".join(c for c in label if c.isalnum() or c in (' ', '_')).rstrip()
    output_png = f"report_{safe_label}.png"
    plt.savefig(output_png, dpi=200)
    print(f"График для '{label}' сохранен в {output_png} и открывается...")

    plt.show()
    plt.close(fig)

    # получается я запустил сайт juice-shop (localhost:3000) запустил контейнер в docker (docker run --name juice-shop -d -p 3000:3000 bkimminich/juice-shop) и создал csv файлы с разнымии потоками через jmeter