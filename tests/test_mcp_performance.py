#!/usr/bin/env python3
"""
MCP服务器性能测试
P3优先级 - 测试性能基准、负载处理和资源使用
"""

import pytest
import json
import tempfile
import os
import time
import asyncio
import psutil
import memory_profiler
from pathlib import Path
from typing import Dict, Any, List
from concurrent.futures import ThreadPoolExecutor, as_completed

from fastmcp import Client


@pytest.mark.performance
@pytest.mark.slow
@pytest.mark.asyncio
class TestResponseTimePerformance:
    """响应时间性能测试"""

    async def test_analyze_structure_response_time(self, mcp_client, sample_files_structure):
        """测试analyze_structure响应时间"""
        # 简单操作应该 < 1秒
        start_time = time.time()
        
        result = await mcp_client.call_tool("analyze_structure", {
            "path": str(sample_files_structure)
        })
        
        end_time = time.time()
        duration = end_time - start_time
        
        assert result.data.get("success") is True
        assert duration < 1.0, f"analyze_structure took too long: {duration:.2f}s"
        
        # 记录基准时间
        print(f"analyze_structure baseline: {duration:.3f}s")

    async def test_pack_files_response_time(self, mcp_client, sample_files_structure):
        """测试pack_files响应时间"""
        # 文件打包应该 < 2秒
        start_time = time.time()
        
        result = await mcp_client.call_tool("pack_files", {
            "path": str(sample_files_structure)
        })
        
        end_time = time.time()
        duration = end_time - start_time
        
        if result.data.get("success") is True:
            assert duration < 2.0, f"pack_files took too long: {duration:.2f}s"
            print(f"pack_files baseline: {duration:.3f}s")

    async def test_list_scenarios_response_time(self, mcp_client):
        """测试list_scenarios响应时间"""
        # 列表操作应该很快 < 0.5秒
        start_time = time.time()
        
        result = await mcp_client.call_tool("list_scenarios")
        
        end_time = time.time()
        duration = end_time - start_time
        
        assert result.data.get("success") is True
        assert duration < 0.5, f"list_scenarios took too long: {duration:.2f}s"
        print(f"list_scenarios baseline: {duration:.3f}s")

    async def test_get_scenario_info_response_time(self, mcp_client):
        """测试get_scenario_info响应时间"""
        # 首先获取场景名
        list_result = await mcp_client.call_tool("list_scenarios")
        scenarios = list_result.data.get("scenarios", {})
        
        if scenarios:
            scenario_name = list(scenarios.keys())[0]
            
            start_time = time.time()
            
            result = await mcp_client.call_tool("get_scenario_info", {
                "name": scenario_name
            })
            
            end_time = time.time()
            duration = end_time - start_time
            
            assert result.data.get("success") is True
            assert duration < 0.5, f"get_scenario_info took too long: {duration:.2f}s"
            print(f"get_scenario_info baseline: {duration:.3f}s")

    async def test_run_scenario_dry_run_performance(self, mcp_client, sample_files_structure):
        """测试dry_run模式的场景执行性能"""
        # Dry run应该很快
        start_time = time.time()
        
        result = await mcp_client.call_tool("run_scenario", {
            "scenario_name": "code_review",
            "path": str(sample_files_structure),
            "dry_run": True
        })
        
        end_time = time.time()
        duration = end_time - start_time
        
        if result.data.get("success") is True:
            # Dry run应该在5秒内完成
            assert duration < 5.0, f"dry_run took too long: {duration:.2f}s"
            print(f"run_scenario dry_run baseline: {duration:.3f}s")

    async def test_init_mcp_response_time(self, mcp_client):
        """测试init_mcp响应时间"""
        start_time = time.time()
        
        result = await mcp_client.call_tool("init_mcp")
        
        end_time = time.time()
        duration = end_time - start_time
        
        assert result.data.get("success") is True
        assert duration < 1.0, f"init_mcp took too long: {duration:.2f}s"
        print(f"init_mcp baseline: {duration:.3f}s")


@pytest.mark.performance
@pytest.mark.slow
@pytest.mark.asyncio
class TestThroughputPerformance:
    """吞吐量性能测试"""

    async def test_concurrent_analyze_requests(self, mcp_client, sample_files_structure):
        """测试并发分析请求处理"""
        # 创建10个并发请求
        num_requests = 10
        start_time = time.time()
        
        tasks = []
        for i in range(num_requests):
            task = mcp_client.call_tool("analyze_structure", {
                "path": str(sample_files_structure)
            })
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        end_time = time.time()
        total_duration = end_time - start_time
        
        # 检查结果
        successful_requests = 0
        for result in results:
            if not isinstance(result, Exception):
                if result.data.get("success") is True:
                    successful_requests += 1
        
        # 至少80%的请求应该成功
        success_rate = successful_requests / num_requests
        assert success_rate >= 0.8, f"Success rate too low: {success_rate:.2%}"
        
        # 平均响应时间应该合理
        avg_response_time = total_duration / num_requests
        assert avg_response_time < 2.0, f"Average response time too high: {avg_response_time:.2f}s"
        
        print(f"Concurrent requests: {num_requests}, Success rate: {success_rate:.2%}, "
              f"Total time: {total_duration:.2f}s, Avg time: {avg_response_time:.3f}s")

    async def test_mixed_operation_throughput(self, mcp_client, sample_files_structure):
        """测试混合操作吞吐量"""
        # 创建不同类型的请求
        tasks = []
        
        # 5个分析请求
        for i in range(5):
            task = mcp_client.call_tool("analyze_structure", {
                "path": str(sample_files_structure)
            })
            tasks.append(("analyze", task))
        
        # 3个打包请求
        for i in range(3):
            task = mcp_client.call_tool("pack_files", {
                "path": str(sample_files_structure)
            })
            tasks.append(("pack", task))
        
        # 2个列表请求
        for i in range(2):
            task = mcp_client.call_tool("list_scenarios")
            tasks.append(("list", task))
        
        start_time = time.time()
        
        # 执行所有请求
        futures = [task for _, task in tasks]
        results = await asyncio.gather(*futures, return_exceptions=True)
        
        end_time = time.time()
        total_duration = end_time - start_time
        
        # 分析结果
        operation_stats = {"analyze": 0, "pack": 0, "list": 0}
        total_successful = 0
        
        for i, result in enumerate(results):
            operation_type = tasks[i][0]
            if not isinstance(result, Exception):
                if result.data.get("success") is True:
                    operation_stats[operation_type] += 1
                    total_successful += 1
        
        total_requests = len(tasks)
        success_rate = total_successful / total_requests
        
        assert success_rate >= 0.8, f"Mixed operations success rate too low: {success_rate:.2%}"
        print(f"Mixed operations - Total: {total_requests}, Successful: {total_successful}, "
              f"Duration: {total_duration:.2f}s, Stats: {operation_stats}")

    async def test_burst_request_handling(self, mcp_client):
        """测试突发请求处理"""
        # 模拟突发流量 - 快速发送大量轻量级请求
        num_requests = 20
        
        start_time = time.time()
        
        tasks = []
        for i in range(num_requests):
            task = mcp_client.call_tool("list_scenarios")
            tasks.append(task)
        
        # 等待一小段时间，然后发送更多请求
        await asyncio.sleep(0.1)
        
        for i in range(10):
            task = mcp_client.call_tool("init_mcp")
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        end_time = time.time()
        total_duration = end_time - start_time
        
        # 统计成功率
        successful_requests = sum(1 for r in results 
                                if not isinstance(r, Exception) and r.data.get("success") is True)
        
        success_rate = successful_requests / len(tasks)
        assert success_rate >= 0.85, f"Burst handling success rate too low: {success_rate:.2%}"
        
        print(f"Burst test - {len(tasks)} requests in {total_duration:.2f}s, "
              f"Success rate: {success_rate:.2%}")


@pytest.mark.performance
@pytest.mark.slow
@pytest.mark.asyncio
class TestMemoryPerformance:
    """内存性能测试"""

    async def test_memory_usage_during_analysis(self, mcp_client, sample_files_structure):
        """测试分析过程中的内存使用"""
        process = psutil.Process()
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        # 执行分析操作
        result = await mcp_client.call_tool("analyze_structure", {
            "path": str(sample_files_structure)
        })
        
        peak_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_growth = peak_memory - initial_memory
        
        assert result.data.get("success") is True
        # 内存增长应该合理 (< 50MB for small projects)
        assert memory_growth < 50, f"Memory growth too large: {memory_growth:.1f}MB"
        
        print(f"Memory usage - Initial: {initial_memory:.1f}MB, "
              f"Peak: {peak_memory:.1f}MB, Growth: {memory_growth:.1f}MB")

    async def test_memory_usage_during_file_packing(self, mcp_client, sample_files_structure):
        """测试文件打包过程中的内存使用"""
        process = psutil.Process()
        initial_memory = process.memory_info().rss / 1024 / 1024  # MB
        
        result = await mcp_client.call_tool("pack_files", {
            "path": str(sample_files_structure)
        })
        
        peak_memory = process.memory_info().rss / 1024 / 1024  # MB
        memory_growth = peak_memory - initial_memory
        
        if result.data.get("success") is True:
            # 文件打包可能需要更多内存，但应该有限制
            assert memory_growth < 100, f"Pack files memory growth too large: {memory_growth:.1f}MB"
            
            print(f"Pack files memory usage - Initial: {initial_memory:.1f}MB, "
                  f"Peak: {peak_memory:.1f}MB, Growth: {memory_growth:.1f}MB")

    async def test_memory_leak_detection(self, mcp_client):
        """测试内存泄漏检测"""
        process = psutil.Process()
        
        # 记录初始内存
        initial_memory = process.memory_info().rss / 1024 / 1024
        
        # 执行多次操作
        for i in range(10):
            await mcp_client.call_tool("list_scenarios")
            await mcp_client.call_tool("init_mcp")
            
            # 每5次检查一次内存
            if i % 5 == 4:
                current_memory = process.memory_info().rss / 1024 / 1024
                memory_growth = current_memory - initial_memory
                
                # 内存增长应该稳定，不应该持续增长
                assert memory_growth < 20, f"Potential memory leak detected: {memory_growth:.1f}MB growth"
        
        final_memory = process.memory_info().rss / 1024 / 1024
        total_growth = final_memory - initial_memory
        
        print(f"Memory leak test - Initial: {initial_memory:.1f}MB, "
              f"Final: {final_memory:.1f}MB, Total growth: {total_growth:.1f}MB")
        
        # 总体内存增长应该很小
        assert total_growth < 30, f"Memory leak suspected: {total_growth:.1f}MB total growth"


@pytest.mark.performance
@pytest.mark.slow
@pytest.mark.asyncio
class TestScalabilityPerformance:
    """可扩展性性能测试"""

    async def test_large_file_structure_handling(self, mcp_client, temp_dir):
        """测试大型文件结构处理"""
        # 创建大型文件结构 (1000个文件)
        for i in range(100):
            sub_dir = temp_dir / f"dir_{i}"
            sub_dir.mkdir()
            for j in range(10):
                (sub_dir / f"file_{j}.txt").write_text(f"Content {i}-{j}")
        
        start_time = time.time()
        
        result = await mcp_client.call_tool("analyze_structure", {
            "path": str(temp_dir)
        })
        
        end_time = time.time()
        duration = end_time - start_time
        
        if result.data.get("success") is True:
            summary = result.data.get("summary", {})
            total_files = summary.get("total_files", 0)
            
            # 应该处理所有文件
            assert total_files >= 1000, f"Expected ~1000 files, got {total_files}"
            
            # 处理时间应该合理 (< 10秒)
            assert duration < 10.0, f"Large structure analysis took too long: {duration:.2f}s"
            
            # 计算处理速度
            files_per_second = total_files / duration
            print(f"Large structure - Files: {total_files}, Time: {duration:.2f}s, "
                  f"Speed: {files_per_second:.1f} files/sec")

    async def test_deep_directory_performance(self, mcp_client, temp_dir):
        """测试深层目录性能"""
        # 创建深层目录结构 (15层)
        current_dir = temp_dir
        for i in range(15):
            current_dir = current_dir / f"level_{i}"
            current_dir.mkdir()
            (current_dir / f"file_{i}.txt").write_text(f"Deep content at level {i}")
        
        start_time = time.time()
        
        result = await mcp_client.call_tool("analyze_structure", {
            "path": str(temp_dir)
        })
        
        end_time = time.time()
        duration = end_time - start_time
        
        if result.data.get("success") is True:
            # 深层目录应该在合理时间内处理完成
            assert duration < 5.0, f"Deep directory analysis took too long: {duration:.2f}s"
            print(f"Deep directory analysis: {duration:.2f}s")
        else:
            # 或者因深度限制被阻止（这也是正确的）
            assert "depth" in result.data.get("error", "").lower()

    async def test_content_size_scalability(self, mcp_client, temp_dir):
        """测试内容大小可扩展性"""
        # 创建不同大小的文件
        file_sizes = [1024, 10240, 102400, 512000]  # 1KB, 10KB, 100KB, 500KB
        
        for i, size in enumerate(file_sizes):
            content = "x" * size
            (temp_dir / f"file_{i}_{size}.txt").write_text(content)
        
        start_time = time.time()
        
        result = await mcp_client.call_tool("pack_files", {
            "path": str(temp_dir)
        })
        
        end_time = time.time()
        duration = end_time - start_time
        
        if result.data.get("success") is True:
            metadata = result.data.get("metadata", {})
            total_size = metadata.get("total_size", 0)
            
            # 应该处理大部分文件（可能跳过最大的）
            assert total_size > 100000, f"Expected significant content, got {total_size} bytes"
            
            # 处理时间应该合理
            assert duration < 5.0, f"Content packing took too long: {duration:.2f}s"
            
            print(f"Content scalability - Size: {total_size} bytes, Time: {duration:.2f}s")


@pytest.mark.performance
@pytest.mark.slow
@pytest.mark.asyncio
class TestLoadTesting:
    """负载测试"""

    async def test_sustained_load(self, mcp_client, sample_files_structure):
        """测试持续负载"""
        # 模拟5分钟的持续负载
        duration_seconds = 60  # 减少到1分钟用于测试
        request_interval = 2  # 每2秒一个请求
        
        start_time = time.time()
        successful_requests = 0
        failed_requests = 0
        response_times = []
        
        while time.time() - start_time < duration_seconds:
            request_start = time.time()
            
            try:
                result = await mcp_client.call_tool("analyze_structure", {
                    "path": str(sample_files_structure)
                })
                
                request_end = time.time()
                response_time = request_end - request_start
                response_times.append(response_time)
                
                if result.data.get("success") is True:
                    successful_requests += 1
                else:
                    failed_requests += 1
                    
            except Exception as e:
                failed_requests += 1
                print(f"Request failed with exception: {e}")
            
            # 等待下一个请求
            await asyncio.sleep(request_interval)
        
        total_requests = successful_requests + failed_requests
        success_rate = successful_requests / total_requests if total_requests > 0 else 0
        
        # 成功率应该很高
        assert success_rate >= 0.9, f"Sustained load success rate too low: {success_rate:.2%}"
        
        # 响应时间应该稳定
        if response_times:
            avg_response_time = sum(response_times) / len(response_times)
            max_response_time = max(response_times)
            
            assert avg_response_time < 2.0, f"Average response time too high: {avg_response_time:.2f}s"
            assert max_response_time < 5.0, f"Max response time too high: {max_response_time:.2f}s"
            
            print(f"Sustained load - Requests: {total_requests}, Success rate: {success_rate:.2%}, "
                  f"Avg response: {avg_response_time:.2f}s, Max response: {max_response_time:.2f}s")

    async def test_spike_load_handling(self, mcp_client):
        """测试峰值负载处理"""
        # 模拟流量峰值 - 短时间内大量请求
        spike_requests = 50
        
        start_time = time.time()
        
        # 创建大量并发请求
        tasks = []
        for i in range(spike_requests):
            # 混合不同类型的请求
            if i % 3 == 0:
                task = mcp_client.call_tool("list_scenarios")
            elif i % 3 == 1:
                task = mcp_client.call_tool("init_mcp")
            else:
                task = mcp_client.call_tool("analyze_structure", {"path": "."})
            
            tasks.append(task)
        
        results = await asyncio.gather(*tasks, return_exceptions=True)
        
        end_time = time.time()
        total_duration = end_time - start_time
        
        # 统计结果
        successful_requests = sum(1 for r in results 
                                if not isinstance(r, Exception) and r.data.get("success") is True)
        
        success_rate = successful_requests / spike_requests
        requests_per_second = spike_requests / total_duration
        
        # 在峰值负载下，成功率应该合理
        assert success_rate >= 0.7, f"Spike load success rate too low: {success_rate:.2%}"
        
        print(f"Spike load - {spike_requests} requests in {total_duration:.2f}s, "
              f"Success rate: {success_rate:.2%}, RPS: {requests_per_second:.1f}")


@pytest.mark.performance
@pytest.mark.asyncio
class TestPerformanceBenchmarks:
    """性能基准测试"""

    async def test_establish_performance_baselines(self, mcp_client, sample_files_structure):
        """建立性能基准线"""
        benchmarks = {}
        
        # 测试各个操作的基准时间
        operations = [
            ("init_mcp", "init_mcp", {}),
            ("list_scenarios", "list_scenarios", {}),
            ("analyze_structure", "analyze_structure", {"path": str(sample_files_structure)}),
            ("pack_files", "pack_files", {"path": str(sample_files_structure)}),
            ("get_scenario_info", "get_scenario_info", {"name": "code_review"}),
        ]
        
        for op_name, tool_name, params in operations:
            times = []
            
            # 每个操作测试5次取平均值
            for i in range(5):
                start_time = time.time()
                
                try:
                    result = await mcp_client.call_tool(tool_name, params)
                    end_time = time.time()
                    
                    if result.data.get("success") is True:
                        times.append(end_time - start_time)
                    else:
                        print(f"Operation {op_name} failed: {result.data.get('error', 'Unknown error')}")
                        
                except Exception as e:
                    print(f"Operation {op_name} exception: {e}")
            
            if times:
                avg_time = sum(times) / len(times)
                min_time = min(times)
                max_time = max(times)
                
                benchmarks[op_name] = {
                    "avg": avg_time,
                    "min": min_time,
                    "max": max_time,
                    "samples": len(times)
                }
                
                print(f"{op_name} - Avg: {avg_time:.3f}s, Min: {min_time:.3f}s, Max: {max_time:.3f}s")
        
        # 保存基准数据
        benchmark_file = Path(__file__).parent / "performance_baselines.json"
        with open(benchmark_file, 'w') as f:
            json.dump(benchmarks, f, indent=2)
        
        # 验证基准合理性
        assert benchmarks["init_mcp"]["avg"] < 1.0, "init_mcp baseline too slow"
        assert benchmarks["list_scenarios"]["avg"] < 0.5, "list_scenarios baseline too slow"
        
        print(f"Performance baselines established: {len(benchmarks)} operations")

    async def test_compare_with_baselines(self, mcp_client, sample_files_structure):
        """与基准线对比"""
        benchmark_file = Path(__file__).parent / "performance_baselines.json"
        
        if not benchmark_file.exists():
            pytest.skip("No performance baselines found")
        
        with open(benchmark_file) as f:
            baselines = json.load(f)
        
        # 测试当前性能
        current_performance = {}
        
        test_cases = [
            ("init_mcp", "init_mcp", {}),
            ("list_scenarios", "list_scenarios", {}),
            ("analyze_structure", "analyze_structure", {"path": str(sample_files_structure)}),
        ]
        
        for op_name, tool_name, params in test_cases:
            if op_name in baselines:
                start_time = time.time()
                
                result = await mcp_client.call_tool(tool_name, params)
                
                end_time = time.time()
                current_time = end_time - start_time
                
                if result.data.get("success") is True:
                    baseline_avg = baselines[op_name]["avg"]
                    performance_ratio = current_time / baseline_avg
                    
                    current_performance[op_name] = {
                        "current": current_time,
                        "baseline": baseline_avg,
                        "ratio": performance_ratio
                    }
                    
                    # 性能不应该显著退化 (超过50%)
                    assert performance_ratio < 1.5, \
                        f"{op_name} performance degraded: {performance_ratio:.2f}x slower than baseline"
                    
                    print(f"{op_name} - Current: {current_time:.3f}s, "
                          f"Baseline: {baseline_avg:.3f}s, Ratio: {performance_ratio:.2f}x")
        
        # 整体性能应该稳定
        ratios = [perf["ratio"] for perf in current_performance.values()]
        if ratios:
            avg_ratio = sum(ratios) / len(ratios)
            assert avg_ratio < 1.3, f"Overall performance degraded: {avg_ratio:.2f}x slower"
            
            print(f"Overall performance ratio: {avg_ratio:.2f}x")


if __name__ == "__main__":
    # 运行性能测试
    pytest.main([__file__, "-v", "--tb=short", "-m", "performance"])