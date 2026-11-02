// sanity_app.cpp — minimal GPU workload for the SPM Gate-0 sanity pass.
// Coalesced streaming over a configurable buffer; always generates L2/GL2 and TX/VMW traffic,
// so a healthy SPM session must produce non-zero samples for GL2C_EA_RDREQ / SQ_WAVES.
//
// build:  hipcc -O2 sanity_app.cpp -o sanity_app
// run:    ./sanity_app [MiB] [iters]
#include <hip/hip_runtime.h>
#include <cstdio>
#include <cstdlib>

__global__ void stream_kernel(float4* __restrict__ out, const float4* __restrict__ in, size_t n4)
{
    size_t i = (size_t) blockIdx.x * blockDim.x + threadIdx.x;
    size_t s = (size_t) gridDim.x * blockDim.x;
    for(; i < n4; i += s)
    {
        float4 v = in[i];
        out[i]   = make_float4(v.x * 1.5f, v.y * 1.5f, v.z * 1.5f, v.w * 1.5f);
    }
}

int main(int argc, char** argv)
{
    int    mb = (argc > 1) ? atoi(argv[1]) : 256;
    int    it = (argc > 2) ? atoi(argv[2]) : 2;
    size_t n4 = (size_t) mb * 1024 * 1024 / sizeof(float4);
    float4 *din = nullptr, *dout = nullptr;
    if(hipMalloc(&din, n4 * sizeof(float4)) != hipSuccess) { printf("malloc failed\n"); return 1; }
    if(hipMalloc(&dout, n4 * sizeof(float4)) != hipSuccess) { printf("malloc failed\n"); return 1; }
    hipMemset(din, 1, n4 * sizeof(float4));
    hipMemset(dout, 0, n4 * sizeof(float4));
    dim3 grid(256), block(128);
    for(int r = 0; r < it; ++r) stream_kernel<<<grid, block>>>(dout, din, n4);
    if(hipDeviceSynchronize() != hipSuccess) { printf("sync failed\n"); return 1; }
    printf("SANDY_DONE mb=%d iters=%d\n", mb, it);
    hipFree(din);
    hipFree(dout);
    return 0;
}
